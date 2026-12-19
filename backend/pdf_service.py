"""Génération PDF des factures via ReportLab (pur Python)."""
import io
import logging
import os
from decimal import Decimal
from typing import TYPE_CHECKING

import reportlab
from dotenv import load_dotenv
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from tenant_file_service import tenant_file_service

if TYPE_CHECKING:
    import models

load_dotenv()

logger = logging.getLogger("syscora.pdf")

_FONT_REGISTERED = False
_LOGO_SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
_LOGO_MAX_WIDTH = 3.5 * cm
_LOGO_MAX_HEIGHT = 2 * cm


def get_societe_from_env() -> dict:
    return {
        "nom": os.getenv("SOCIETE_NOM", "Syscora Demo SAS"),
        "adresse": os.getenv(
            "SOCIETE_ADRESSE",
            "12 rue de la Comptabilité\n75001 Paris",
        ),
        "siret": os.getenv("SOCIETE_SIRET", "123 456 789 00012"),
        "tva": os.getenv("SOCIETE_TVA", "FR12345678901"),
    }


def get_societe_config(db: Session | None = None, slug: str = "default") -> dict:
    fallback = get_societe_from_env()
    if db is None:
        return fallback

    from models import ParametresSociete
    from devise_service import resolve_devise

    params = db.query(ParametresSociete).filter(ParametresSociete.id == 1).first()
    if not params:
        return fallback

    return {
        "nom": params.nom or fallback["nom"],
        "adresse": params.adresse or fallback["adresse"],
        "siret": params.siret,
        "tva": params.tva_intracom,
        "rccm": params.rccm,
        "numero_contribuable": params.numero_contribuable,
        "devise": resolve_devise(db, params),
        "logo_url": params.logo_url,
        "logo_path": tenant_file_service.get_current_logo_path(slug),
    }


def _register_fonts() -> None:
    global _FONT_REGISTERED
    if _FONT_REGISTERED:
        return
    fonts_dir = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    dejavu = os.path.join(fonts_dir, "DejaVuSans.ttf")
    dejavu_bold = os.path.join(fonts_dir, "DejaVuSans-Bold.ttf")
    if os.path.isfile(dejavu):
        pdfmetrics.registerFont(TTFont("DejaVu", dejavu))
        if os.path.isfile(dejavu_bold):
            pdfmetrics.registerFont(TTFont("DejaVu-Bold", dejavu_bold))
    _FONT_REGISTERED = True


def _font_name(*, bold: bool = False) -> str:
    _register_fonts()
    if "DejaVu" in pdfmetrics.getRegisteredFontNames():
        return "DejaVu-Bold" if bold else "DejaVu"
    return "Helvetica-Bold" if bold else "Helvetica"


def _fmt_money(value, societe: dict | None = None) -> str:
    from devise_service import decimales, symbole

    devise = (societe or {}).get("devise", "EUR")
    amount = Decimal(str(value))
    formatted = f"{amount:,.{decimales(devise)}f}".replace(",", "\u00a0").replace(".", ",")
    return f"{formatted} {symbole(devise)}"


def _fmt_date(dt) -> str:
    if dt is None:
        return "—"
    return dt.strftime("%d/%m/%Y")


def _build_header_flowables(societe: dict, title_style, normal_style) -> list:
    """En-tête du document : logo (si défini et lisible) + identité société."""
    info: list = [Paragraph(societe.get("nom", ""), title_style)]
    for line in (societe.get("adresse") or "").split("\n"):
        if line.strip():
            info.append(Paragraph(line, normal_style))
    if societe.get("rccm"):
        info.append(Paragraph(f"RCCM : {societe['rccm']}", normal_style))
    if societe.get("numero_contribuable"):
        info.append(Paragraph(f"Compte contribuable : {societe['numero_contribuable']}", normal_style))
    if societe.get("siret"):
        info.append(Paragraph(f"SIRET : {societe['siret']}", normal_style))
    if societe.get("tva"):
        info.append(Paragraph(f"TVA intracommunautaire : {societe['tva']}", normal_style))

    logo_path = societe.get("logo_path")
    if logo_path and logo_path.suffix.lower() in _LOGO_SUPPORTED_EXTS:
        try:
            logo = Image(str(logo_path))
            ratio = min(_LOGO_MAX_WIDTH / logo.imageWidth, _LOGO_MAX_HEIGHT / logo.imageHeight, 1)
            logo.drawWidth = logo.imageWidth * ratio
            logo.drawHeight = logo.imageHeight * ratio
            header = Table(
                [[logo, info]],
                colWidths=[_LOGO_MAX_WIDTH + 0.3 * cm, None],
            )
            header.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]))
            return [header]
        except Exception:
            logger.exception("Logo société illisible, en-tête sans logo (%s)", logo_path)

    return info


def generate_facture_pdf(facture: "models.Facture", societe: dict) -> bytes:
    """Construit le PDF d'une facture émise ou payée."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    normal = ParagraphStyle(
        "NormalFR",
        parent=styles["Normal"],
        fontName=_font_name(),
        fontSize=10,
        leading=14,
    )
    title = ParagraphStyle(
        "TitleFR",
        parent=styles["Heading1"],
        fontName=_font_name(bold=True),
        fontSize=16,
        spaceAfter=12,
    )
    subtitle = ParagraphStyle(
        "SubtitleFR",
        parent=styles["Normal"],
        fontName=_font_name(bold=True),
        fontSize=11,
        spaceAfter=6,
    )

    story: list = []

    story.extend(_build_header_flowables(societe, title, normal))

    story.append(Spacer(1, 0.5 * cm))

    type_label = "Facture de vente" if facture.type == "VENTE" else "Facture d'achat"
    brouillon = " — BROUILLON (sans valeur comptable)" if facture.statut == "BROUILLON" else ""
    story.append(Paragraph(f"{type_label} n° {facture.numero}{brouillon}", subtitle))
    story.append(Paragraph(f"Date : {_fmt_date(facture.date_facture)}", normal))
    if facture.date_echeance:
        story.append(Paragraph(f"Échéance : {_fmt_date(facture.date_echeance)}", normal))
    story.append(Paragraph(f"Statut : {facture.statut}", normal))
    if facture.reference_externe:
        story.append(Paragraph(f"Réf. externe : {facture.reference_externe}", normal))

    story.append(Spacer(1, 0.5 * cm))

    tiers = facture.tiers
    if tiers:
        story.append(Paragraph("Tiers", subtitle))
        story.append(Paragraph(tiers.raison_sociale, normal))
        if tiers.adresse:
            for line in tiers.adresse.split("\n"):
                if line.strip():
                    story.append(Paragraph(line, normal))
        if tiers.siret:
            story.append(Paragraph(f"SIRET : {tiers.siret}", normal))

    story.append(Spacer(1, 0.5 * cm))

    headers = ["Désignation", "Qté", "PU HT", "Montant HT", "TVA %", "Montant TTC"]
    rows = [headers]
    for ligne in facture.lignes:
        taux = ligne.taux_tva.taux if ligne.taux_tva else 0
        rows.append([
            ligne.designation,
            str(ligne.quantite),
            _fmt_money(ligne.prix_unitaire_ht, societe),
            _fmt_money(ligne.montant_ht, societe),
            f"{taux:g} %",
            _fmt_money(ligne.montant_ttc, societe),
        ])

    table = Table(
        rows,
        colWidths=[6.5 * cm, 1.5 * cm, 2.5 * cm, 2.5 * cm, 1.5 * cm, 2.5 * cm],
        repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F5496")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), _font_name(bold=True)),
        ("FONTNAME", (0, 1), (-1, -1), _font_name()),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)

    story.append(Spacer(1, 0.5 * cm))

    totals = Table(
        [
            ["Total HT", _fmt_money(facture.total_ht, societe)],
            ["Total TVA", _fmt_money(facture.total_tva, societe)],
            ["Total TTC", _fmt_money(facture.total_ttc, societe)],
        ],
        colWidths=[4 * cm, 3 * cm],
        hAlign="RIGHT",
    )
    totals.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _font_name()),
        ("FONTNAME", (0, -1), (-1, -1), _font_name(bold=True)),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(totals)

    if facture.notes:
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph("Notes", subtitle))
        story.append(Paragraph(facture.notes, normal))

    doc.build(story)
    return buffer.getvalue()


def generate_devis_pdf(devis: "models.Devis", societe: dict) -> bytes:
    """Construit le PDF d'un devis envoyé (ou statut ultérieur)."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    normal = ParagraphStyle(
        "NormalFR",
        parent=styles["Normal"],
        fontName=_font_name(),
        fontSize=10,
        leading=14,
    )
    title = ParagraphStyle(
        "TitleFR",
        parent=styles["Heading1"],
        fontName=_font_name(bold=True),
        fontSize=16,
        spaceAfter=12,
    )
    subtitle = ParagraphStyle(
        "SubtitleFR",
        parent=styles["Normal"],
        fontName=_font_name(bold=True),
        fontSize=11,
        spaceAfter=6,
    )

    story: list = []

    story.extend(_build_header_flowables(societe, title, normal))

    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph(f"Devis n° {devis.numero}", subtitle))
    story.append(Paragraph(f"Date : {_fmt_date(devis.date_devis)}", normal))
    story.append(Paragraph(f"Valable jusqu'au : {_fmt_date(devis.date_validite)}", normal))

    story.append(Spacer(1, 0.5 * cm))

    tiers = devis.tiers
    if tiers:
        story.append(Paragraph("Client", subtitle))
        story.append(Paragraph(tiers.raison_sociale, normal))
        if tiers.adresse:
            for line in tiers.adresse.split("\n"):
                if line.strip():
                    story.append(Paragraph(line, normal))
        if tiers.siret:
            story.append(Paragraph(f"SIRET : {tiers.siret}", normal))

    story.append(Spacer(1, 0.5 * cm))

    headers = ["Désignation", "Qté", "PU HT", "Montant HT", "TVA %", "Montant TTC"]
    rows = [headers]
    for ligne in devis.lignes:
        taux = ligne.taux_tva.taux if ligne.taux_tva else 0
        rows.append([
            ligne.designation,
            str(ligne.quantite),
            _fmt_money(ligne.prix_unitaire_ht, societe),
            _fmt_money(ligne.montant_ht, societe),
            f"{taux:g} %",
            _fmt_money(ligne.montant_ttc, societe),
        ])

    table = Table(
        rows,
        colWidths=[6.5 * cm, 1.5 * cm, 2.5 * cm, 2.5 * cm, 1.5 * cm, 2.5 * cm],
        repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F5496")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), _font_name(bold=True)),
        ("FONTNAME", (0, 1), (-1, -1), _font_name()),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)

    story.append(Spacer(1, 0.5 * cm))

    totals = Table(
        [
            ["Total HT", _fmt_money(devis.total_ht, societe)],
            ["Total TVA", _fmt_money(devis.total_tva, societe)],
            ["Total TTC", _fmt_money(devis.total_ttc, societe)],
        ],
        colWidths=[4 * cm, 3 * cm],
        hAlign="RIGHT",
    )
    totals.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _font_name()),
        ("FONTNAME", (0, -1), (-1, -1), _font_name(bold=True)),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(totals)

    if devis.notes:
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph("Notes", subtitle))
        story.append(Paragraph(devis.notes, normal))

    story.append(Spacer(1, 1 * cm))
    story.append(Paragraph(
        f"Devis valable jusqu'au {_fmt_date(devis.date_validite)} — bon pour accord, date et signature :",
        normal,
    ))

    doc.build(story)
    return buffer.getvalue()


def generate_avoir_pdf(avoir: "models.Avoir", societe: dict) -> bytes:
    """Construit le PDF d'un avoir (crédit note) émis."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    normal = ParagraphStyle(
        "NormalFR", parent=styles["Normal"], fontName=_font_name(), fontSize=10, leading=14,
    )
    title = ParagraphStyle(
        "TitleFR", parent=styles["Heading1"], fontName=_font_name(bold=True), fontSize=16, spaceAfter=12,
    )
    avoir_title = ParagraphStyle(
        "AvoirTitle", parent=styles["Heading1"], fontName=_font_name(bold=True),
        fontSize=20, spaceAfter=12, textColor=colors.HexColor("#B45309"),
    )
    subtitle = ParagraphStyle(
        "SubtitleFR", parent=styles["Normal"], fontName=_font_name(bold=True), fontSize=11, spaceAfter=6,
    )

    story: list = []

    story.extend(_build_header_flowables(societe, title, normal))

    story.append(Spacer(1, 0.5 * cm))

    facture = avoir.facture_origine
    story.append(Paragraph(f"AVOIR n° {avoir.numero_avoir}", avoir_title))
    story.append(Paragraph(f"Date : {_fmt_date(avoir.date_avoir)}", normal))
    if facture:
        story.append(Paragraph(f"Facture d'origine : {facture.numero}", normal))
    story.append(Paragraph(f"Motif : {avoir.motif}", normal))

    story.append(Spacer(1, 0.5 * cm))

    tiers = avoir.tiers
    if tiers:
        story.append(Paragraph("Tiers", subtitle))
        story.append(Paragraph(tiers.raison_sociale, normal))
        if tiers.adresse:
            for line in tiers.adresse.split("\n"):
                if line.strip():
                    story.append(Paragraph(line, normal))
        if tiers.siret:
            story.append(Paragraph(f"SIRET : {tiers.siret}", normal))

    story.append(Spacer(1, 0.5 * cm))

    headers = ["Désignation", "Qté", "PU HT", "Montant HT", "TVA %", "Montant TTC"]
    rows = [headers]
    for ligne in avoir.lignes:
        taux = ligne.taux_tva.taux if ligne.taux_tva else 0
        rows.append([
            ligne.designation,
            str(ligne.quantite),
            _fmt_money(ligne.prix_unitaire_ht, societe),
            _fmt_money(ligne.montant_ht, societe),
            f"{taux:g} %",
            _fmt_money(ligne.montant_ttc, societe),
        ])

    table = Table(
        rows,
        colWidths=[6.5 * cm, 1.5 * cm, 2.5 * cm, 2.5 * cm, 1.5 * cm, 2.5 * cm],
        repeatRows=1,
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#B45309")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), _font_name(bold=True)),
        ("FONTNAME", (0, 1), (-1, -1), _font_name()),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)

    story.append(Spacer(1, 0.5 * cm))

    totals = Table(
        [
            ["Total HT", _fmt_money(avoir.montant_ht, societe)],
            ["Total TVA", _fmt_money(avoir.montant_tva, societe)],
            ["Total TTC", _fmt_money(avoir.montant_ttc, societe)],
        ],
        colWidths=[4 * cm, 3 * cm],
        hAlign="RIGHT",
    )
    totals.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _font_name()),
        ("FONTNAME", (0, -1), (-1, -1), _font_name(bold=True)),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(totals)

    if facture:
        story.append(Spacer(1, 0.5 * cm))
        portee = "totalement" if avoir.montant_ttc >= facture.total_ttc else "partiellement"
        story.append(Paragraph(
            f"Cet avoir annule et remplace {portee} la facture {facture.numero}.",
            normal,
        ))

    doc.build(story)
    return buffer.getvalue()
