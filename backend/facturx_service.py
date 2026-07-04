"""Service Factur-X (Epic 7 — TICKET-164).

Génère un PDF/A-3 avec XML CII embarqué, profil EN 16931, à partir d'une
facture de vente émise ou payée. Le XML est validé contre les XSD officiels
par la librairie `factur-x` (Akretion) au moment de l'embarquement.
"""
from __future__ import annotations

from decimal import Decimal
from xml.sax.saxutils import escape

from sqlalchemy.orm import Session

import models
from pdf_service import generate_facture_pdf, get_societe_config

_NS = (
    'xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100" '
    'xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100" '
    'xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"'
)

_GUIDELINE_EN16931 = "urn:cen.eu:en16931:2017"


def _fmt(value) -> str:
    return f"{Decimal(str(value)):.2f}"


def _fmt_qty(value) -> str:
    return f"{Decimal(str(value)):.4f}"


def _date_102(dt) -> str:
    return dt.strftime("%Y%m%d")


def verifier_champs_legaux(facture: models.Facture, societe: dict) -> list[str]:
    """Retourne la liste (en français) des champs légaux manquants."""
    manquants: list[str] = []
    if not societe.get("nom"):
        manquants.append("Nom de la société (paramètres société)")
    if not societe.get("adresse"):
        manquants.append("Adresse de la société (paramètres société)")
    if not societe.get("siret"):
        manquants.append("SIRET de la société (paramètres société)")
    if not societe.get("tva"):
        manquants.append("N° TVA intracommunautaire de la société (paramètres société)")
    tiers = facture.tiers
    if not tiers:
        manquants.append("Tiers de la facture")
        return manquants
    if not tiers.raison_sociale:
        manquants.append("Raison sociale du client")
    if not tiers.adresse:
        manquants.append("Adresse du client (fiche tiers)")
    if not tiers.siret:
        manquants.append("SIRET du client (fiche tiers)")
    if not getattr(tiers, "tva_intracom", None):
        manquants.append("N° TVA intracommunautaire du client (fiche tiers)")
    if not facture.lignes:
        manquants.append("Lignes de facture")
    return manquants


def _ventilation_tva(facture: models.Facture) -> list[dict]:
    """Regroupe les lignes par taux de TVA : base HT et montant TVA par taux."""
    groupes: dict[Decimal, dict] = {}
    for ligne in facture.lignes:
        taux = Decimal(str(ligne.taux_tva.taux)) if ligne.taux_tva else Decimal("0")
        g = groupes.setdefault(taux, {"taux": taux, "base": Decimal("0"), "tva": Decimal("0")})
        g["base"] += Decimal(str(ligne.montant_ht))
        g["tva"] += Decimal(str(ligne.montant_tva))
    return [groupes[k] for k in sorted(groupes)]


def _party_xml(tag: str, *, nom: str, siret: str, adresse: str, code_pays: str, tva: str | None) -> str:
    lignes_adresse = [l.strip() for l in (adresse or "").split("\n") if l.strip()]
    ligne_un = escape(lignes_adresse[0]) if lignes_adresse else ""
    ligne_deux = f"<ram:LineTwo>{escape(lignes_adresse[1])}</ram:LineTwo>" if len(lignes_adresse) > 1 else ""
    ville = escape(lignes_adresse[-1]) if len(lignes_adresse) > 1 else ""
    siren = (siret or "")[:9]
    tva_xml = (
        f'<ram:SpecifiedTaxRegistration><ram:ID schemeID="VA">{escape(tva)}</ram:ID></ram:SpecifiedTaxRegistration>'
        if tva else ""
    )
    return (
        f"<ram:{tag}>"
        f"<ram:Name>{escape(nom)}</ram:Name>"
        f'<ram:SpecifiedLegalOrganization><ram:ID schemeID="0002">{escape(siren)}</ram:ID></ram:SpecifiedLegalOrganization>'
        f"<ram:PostalTradeAddress>"
        f"<ram:LineOne>{ligne_un}</ram:LineOne>"
        f"{ligne_deux}"
        f"<ram:CityName>{ville}</ram:CityName>"
        f"<ram:CountryID>{escape(code_pays or 'FR')}</ram:CountryID>"
        f"</ram:PostalTradeAddress>"
        f"{tva_xml}"
        f"</ram:{tag}>"
    )


def build_cii_xml(facture: models.Facture, societe: dict) -> bytes:
    """Construit le XML CII (profil EN 16931) d'une facture de vente."""
    tiers = facture.tiers
    devise = "EUR"

    lignes_xml = []
    for idx, ligne in enumerate(facture.lignes, start=1):
        taux = Decimal(str(ligne.taux_tva.taux)) if ligne.taux_tva else Decimal("0")
        lignes_xml.append(
            "<ram:IncludedSupplyChainTradeLineItem>"
            f"<ram:AssociatedDocumentLineDocument><ram:LineID>{idx}</ram:LineID></ram:AssociatedDocumentLineDocument>"
            f"<ram:SpecifiedTradeProduct><ram:Name>{escape(ligne.designation)}</ram:Name></ram:SpecifiedTradeProduct>"
            "<ram:SpecifiedLineTradeAgreement>"
            f"<ram:NetPriceProductTradePrice><ram:ChargeAmount>{_fmt_qty(ligne.prix_unitaire_ht)}</ram:ChargeAmount></ram:NetPriceProductTradePrice>"
            "</ram:SpecifiedLineTradeAgreement>"
            "<ram:SpecifiedLineTradeDelivery>"
            f'<ram:BilledQuantity unitCode="C62">{_fmt_qty(ligne.quantite)}</ram:BilledQuantity>'
            "</ram:SpecifiedLineTradeDelivery>"
            "<ram:SpecifiedLineTradeSettlement>"
            "<ram:ApplicableTradeTax>"
            "<ram:TypeCode>VAT</ram:TypeCode>"
            "<ram:CategoryCode>S</ram:CategoryCode>"
            f"<ram:RateApplicablePercent>{_fmt(taux)}</ram:RateApplicablePercent>"
            "</ram:ApplicableTradeTax>"
            "<ram:SpecifiedTradeSettlementLineMonetarySummation>"
            f"<ram:LineTotalAmount>{_fmt(ligne.montant_ht)}</ram:LineTotalAmount>"
            "</ram:SpecifiedTradeSettlementLineMonetarySummation>"
            "</ram:SpecifiedLineTradeSettlement>"
            "</ram:IncludedSupplyChainTradeLineItem>"
        )

    taxes_xml = []
    for groupe in _ventilation_tva(facture):
        taxes_xml.append(
            "<ram:ApplicableTradeTax>"
            f"<ram:CalculatedAmount>{_fmt(groupe['tva'])}</ram:CalculatedAmount>"
            "<ram:TypeCode>VAT</ram:TypeCode>"
            f"<ram:BasisAmount>{_fmt(groupe['base'])}</ram:BasisAmount>"
            "<ram:CategoryCode>S</ram:CategoryCode>"
            f"<ram:RateApplicablePercent>{_fmt(groupe['taux'])}</ram:RateApplicablePercent>"
            "</ram:ApplicableTradeTax>"
        )

    echeance_xml = ""
    if facture.date_echeance:
        echeance_xml = (
            "<ram:SpecifiedTradePaymentTerms>"
            "<ram:DueDateDateTime>"
            f'<udt:DateTimeString format="102">{_date_102(facture.date_echeance)}</udt:DateTimeString>'
            "</ram:DueDateDateTime>"
            "</ram:SpecifiedTradePaymentTerms>"
        )

    vendeur = _party_xml(
        "SellerTradeParty",
        nom=societe.get("nom", ""),
        siret=societe.get("siret", ""),
        adresse=societe.get("adresse", ""),
        code_pays="FR",
        tva=societe.get("tva"),
    )
    acheteur = _party_xml(
        "BuyerTradeParty",
        nom=tiers.raison_sociale,
        siret=tiers.siret or "",
        adresse=tiers.adresse or "",
        code_pays=getattr(tiers, "code_pays", "FR") or "FR",
        tva=getattr(tiers, "tva_intracom", None),
    )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<rsm:CrossIndustryInvoice {_NS}>"
        "<rsm:ExchangedDocumentContext>"
        "<ram:GuidelineSpecifiedDocumentContextParameter>"
        f"<ram:ID>{_GUIDELINE_EN16931}</ram:ID>"
        "</ram:GuidelineSpecifiedDocumentContextParameter>"
        "</rsm:ExchangedDocumentContext>"
        "<rsm:ExchangedDocument>"
        f"<ram:ID>{escape(facture.numero)}</ram:ID>"
        "<ram:TypeCode>380</ram:TypeCode>"
        "<ram:IssueDateTime>"
        f'<udt:DateTimeString format="102">{_date_102(facture.date_facture)}</udt:DateTimeString>'
        "</ram:IssueDateTime>"
        "</rsm:ExchangedDocument>"
        "<rsm:SupplyChainTradeTransaction>"
        + "".join(lignes_xml)
        + "<ram:ApplicableHeaderTradeAgreement>"
        + vendeur
        + acheteur
        + "</ram:ApplicableHeaderTradeAgreement>"
        "<ram:ApplicableHeaderTradeDelivery/>"
        "<ram:ApplicableHeaderTradeSettlement>"
        f"<ram:InvoiceCurrencyCode>{devise}</ram:InvoiceCurrencyCode>"
        + "".join(taxes_xml)
        + echeance_xml
        + "<ram:SpecifiedTradeSettlementHeaderMonetarySummation>"
        f"<ram:LineTotalAmount>{_fmt(facture.total_ht)}</ram:LineTotalAmount>"
        f"<ram:TaxBasisTotalAmount>{_fmt(facture.total_ht)}</ram:TaxBasisTotalAmount>"
        f'<ram:TaxTotalAmount currencyID="{devise}">{_fmt(facture.total_tva)}</ram:TaxTotalAmount>'
        f"<ram:GrandTotalAmount>{_fmt(facture.total_ttc)}</ram:GrandTotalAmount>"
        f"<ram:DuePayableAmount>{_fmt(facture.total_ttc)}</ram:DuePayableAmount>"
        "</ram:SpecifiedTradeSettlementHeaderMonetarySummation>"
        "</ram:ApplicableHeaderTradeSettlement>"
        "</rsm:SupplyChainTradeTransaction>"
        "</rsm:CrossIndustryInvoice>"
    )
    return xml.encode("utf-8")


def generate_facturx_pdf(facture: models.Facture, db: Session | None = None, slug: str = "default") -> bytes:
    """Génère le PDF/A-3 Factur-X (profil EN 16931) d'une facture émise/payée."""
    from facturx import generate_from_binary

    societe = get_societe_config(db, slug)
    pdf_base = generate_facture_pdf(facture, societe)
    xml = build_cii_xml(facture, societe)
    return generate_from_binary(
        pdf_base,
        xml,
        flavor="factur-x",
        level="en16931",
        check_xsd=True,
        check_schematron=False,
        pdf_metadata={
            "author": societe.get("nom", ""),
            "keywords": "Factur-X, EN 16931",
            "title": f"Facture {facture.numero}",
            "subject": f"Facture {facture.numero} émise par {societe.get('nom', '')}",
        },
    )
