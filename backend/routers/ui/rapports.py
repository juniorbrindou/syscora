import csv
import io
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

import models
import schemas
from audit_service import get_client_ip, log_audit
from auth import get_current_user
from database import get_db

router = APIRouter(prefix="/rapports", tags=["Rapports Comptables"])


def _bornes_exercice(exercice: int, mois_debut: int = 1, mois_fin: int = 12):
    """Bornes [début, fin[ (fin exclue = 1er du mois suivant) en UTC."""
    from datetime import datetime, timezone
    debut = datetime(exercice, mois_debut, 1, tzinfo=timezone.utc)
    fin_excl = (
        datetime(exercice + 1, 1, 1, tzinfo=timezone.utc)
        if mois_fin == 12
        else datetime(exercice, mois_fin + 1, 1, tzinfo=timezone.utc)
    )
    return debut, fin_excl


# ── Balance des Comptes ───────────────────────────────────────────────────────

class BalanceLigne(schemas.BaseModel if hasattr(schemas, 'BaseModel') else object):
    pass


from pydantic import BaseModel


class BalanceLigne(BaseModel):
    compte_numero: str
    compte_libelle: str
    classe: int
    debit_total: Decimal
    credit_total: Decimal
    solde_debiteur: Decimal
    solde_crediteur: Decimal


class BalanceResponse(BaseModel):
    exercice: int
    date_debut: Optional[str]
    date_fin: Optional[str]
    lignes: List[BalanceLigne]
    total_debit: Decimal
    total_credit: Decimal


@router.get("/balance", response_model=schemas.ApiResponse[BalanceResponse])
def balance_des_comptes(
    exercice: int = Query(..., description="Année de l'exercice"),
    mois_debut: int = Query(1, ge=1, le=12),
    mois_fin: int = Query(12, ge=1, le=12),
    classe: int = Query(None, ge=1, le=7),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    from datetime import timedelta
    from plan_compte_service import get_active_plan
    debut, fin_excl = _bornes_exercice(exercice, mois_debut, mois_fin)
    fin = fin_excl - timedelta(days=1)
    plan = get_active_plan(db)

    lignes_gl = (
        db.query(models.LigneEcriture)
        .join(models.EcritureGrandLivre)
        .join(models.CompteGeneral)
        .filter(
            models.EcritureGrandLivre.date_ecriture >= debut,
            models.EcritureGrandLivre.date_ecriture < fin_excl,
            models.CompteGeneral.chart_of_accounts == plan.value,
        )
        .options(
            joinedload(models.LigneEcriture.compte).joinedload(models.CompteGeneral.classe)
        )
        .all()
    )

    aggregats: dict[int, dict] = {}
    for lg in lignes_gl:
        compte = lg.compte
        if classe and compte.classe.numero != classe:
            continue
        if compte.id not in aggregats:
            aggregats[compte.id] = {
                "compte_numero": compte.numero,
                "compte_libelle": compte.libelle,
                "classe": compte.classe.numero,
                "debit": Decimal("0"),
                "credit": Decimal("0"),
            }
        aggregats[compte.id]["debit"] += Decimal(str(lg.debit))
        aggregats[compte.id]["credit"] += Decimal(str(lg.credit))

    result_lignes = []
    total_debit = Decimal("0")
    total_credit = Decimal("0")

    for agg in sorted(aggregats.values(), key=lambda x: x["compte_numero"]):
        solde_d = max(agg["debit"] - agg["credit"], Decimal("0"))
        solde_c = max(agg["credit"] - agg["debit"], Decimal("0"))
        result_lignes.append(BalanceLigne(
            compte_numero=agg["compte_numero"],
            compte_libelle=agg["compte_libelle"],
            classe=agg["classe"],
            debit_total=agg["debit"],
            credit_total=agg["credit"],
            solde_debiteur=solde_d,
            solde_crediteur=solde_c,
        ))
        total_debit += agg["debit"]
        total_credit += agg["credit"]

    return schemas.ApiResponse(data=BalanceResponse(
        exercice=exercice,
        date_debut=debut.date().isoformat(),
        date_fin=fin.date().isoformat(),
        lignes=result_lignes,
        total_debit=total_debit,
        total_credit=total_credit,
    ))


# ── Compte de Résultat ────────────────────────────────────────────────────────

class ResultatLigne(BaseModel):
    compte_numero: str
    compte_libelle: str
    montant: Decimal


class ResultatResponse(BaseModel):
    exercice: int
    charges: List[ResultatLigne]
    produits: List[ResultatLigne]
    total_charges: Decimal
    total_produits: Decimal
    resultat_net: Decimal


@router.get("/resultat", response_model=schemas.ApiResponse[ResultatResponse])
def compte_de_resultat(
    exercice: int = Query(...),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    from plan_compte_service import get_active_plan
    debut, fin_excl = _bornes_exercice(exercice)
    plan = get_active_plan(db)

    lignes_gl = (
        db.query(models.LigneEcriture)
        .join(models.EcritureGrandLivre)
        .join(models.CompteGeneral)
        .filter(
            models.EcritureGrandLivre.date_ecriture >= debut,
            models.EcritureGrandLivre.date_ecriture < fin_excl,
            models.CompteGeneral.chart_of_accounts == plan.value,
            models.CompteGeneral.type.in_([
                models.TypeCompteGeneral.CHARGE,
                models.TypeCompteGeneral.PRODUIT,
            ])
        )
        .options(joinedload(models.LigneEcriture.compte))
        .all()
    )

    charges_agg: dict[str, dict] = {}
    produits_agg: dict[str, dict] = {}

    for lg in lignes_gl:
        compte = lg.compte
        solde = Decimal(str(lg.debit)) - Decimal(str(lg.credit))
        target = charges_agg if compte.type == models.TypeCompteGeneral.CHARGE else produits_agg
        if compte.numero not in target:
            target[compte.numero] = {"libelle": compte.libelle, "montant": Decimal("0")}
        target[compte.numero]["montant"] += solde if compte.type == models.TypeCompteGeneral.CHARGE else -solde

    charges = [
        ResultatLigne(compte_numero=k, compte_libelle=v["libelle"], montant=v["montant"])
        for k, v in sorted(charges_agg.items())
    ]
    produits = [
        ResultatLigne(compte_numero=k, compte_libelle=v["libelle"], montant=v["montant"])
        for k, v in sorted(produits_agg.items())
    ]

    total_charges = sum(l.montant for l in charges)
    total_produits = sum(l.montant for l in produits)

    return schemas.ApiResponse(data=ResultatResponse(
        exercice=exercice,
        charges=charges,
        produits=produits,
        total_charges=total_charges,
        total_produits=total_produits,
        resultat_net=total_produits - total_charges,
    ))


# ── Bilan Simplifié ───────────────────────────────────────────────────────────

class BilanSection(BaseModel):
    libelle: str
    lignes: List[ResultatLigne]
    total: Decimal


class BilanResponse(BaseModel):
    exercice: int
    actif: List[BilanSection]
    passif: List[BilanSection]
    total_actif: Decimal
    total_passif: Decimal


@router.get("/bilan", response_model=schemas.ApiResponse[BilanResponse])
def bilan(
    exercice: int = Query(...),
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    """Bilan simplifié au 31/12 : chaque compte de bilan va à l'actif s'il est débiteur,
    au passif s'il est créditeur ; le résultat de l'exercice équilibre le tout."""
    from plan_compte_service import get_active_plan
    _, fin_excl = _bornes_exercice(exercice)
    plan = get_active_plan(db)

    lignes_gl = (
        db.query(models.LigneEcriture)
        .join(models.EcritureGrandLivre)
        .join(models.CompteGeneral)
        .filter(
            models.EcritureGrandLivre.date_ecriture < fin_excl,
            models.CompteGeneral.chart_of_accounts == plan.value,
        )
        .options(joinedload(models.LigneEcriture.compte))
        .all()
    )

    bilan_types = (
        models.TypeCompteGeneral.ACTIF,
        models.TypeCompteGeneral.PASSIF,
        models.TypeCompteGeneral.BILAN,
    )
    comptes: dict[str, dict] = {}
    resultat = Decimal("0")  # produits - charges

    for lg in lignes_gl:
        compte = lg.compte
        net = Decimal(str(lg.debit)) - Decimal(str(lg.credit))
        if compte.type in bilan_types:
            c = comptes.setdefault(compte.numero, {"libelle": compte.libelle, "net": Decimal("0")})
            c["net"] += net
        else:
            resultat -= net

    actif_lignes: list[ResultatLigne] = []
    passif_lignes: list[ResultatLigne] = []
    for numero, c in sorted(comptes.items()):
        if c["net"] > 0:
            actif_lignes.append(ResultatLigne(compte_numero=numero, compte_libelle=c["libelle"], montant=c["net"]))
        elif c["net"] < 0:
            passif_lignes.append(ResultatLigne(compte_numero=numero, compte_libelle=c["libelle"], montant=-c["net"]))

    if resultat > 0:
        passif_lignes.append(ResultatLigne(compte_numero="", compte_libelle="Résultat de l'exercice (bénéfice)", montant=resultat))
    elif resultat < 0:
        actif_lignes.append(ResultatLigne(compte_numero="", compte_libelle="Résultat de l'exercice (perte)", montant=-resultat))

    actif_section = BilanSection(libelle="Actif", lignes=actif_lignes, total=sum((l.montant for l in actif_lignes), Decimal("0")))
    passif_section = BilanSection(libelle="Passif", lignes=passif_lignes, total=sum((l.montant for l in passif_lignes), Decimal("0")))

    return schemas.ApiResponse(data=BilanResponse(
        exercice=exercice,
        actif=[actif_section],
        passif=[passif_section],
        total_actif=actif_section.total,
        total_passif=passif_section.total,
    ))


# ── Export FEC ────────────────────────────────────────────────────────────────

@router.get("/fec", response_class=StreamingResponse)
def export_fec(
    http_request: Request,
    exercice: int = Query(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    Export FEC (Fichier des Écritures Comptables) au format DGFiP.
    Format: CSV avec séparateur | conforme à l'article L47 A du LPF.
    """
    from datetime import datetime, timezone
    debut = datetime(exercice, 1, 1, tzinfo=timezone.utc)
    fin = datetime(exercice, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

    ecritures = (
        db.query(models.EcritureGrandLivre)
        .options(
            joinedload(models.EcritureGrandLivre.journal),
            joinedload(models.EcritureGrandLivre.lignes).joinedload(models.LigneEcriture.compte),
        )
        .filter(
            models.EcritureGrandLivre.date_ecriture >= debut,
            models.EcritureGrandLivre.date_ecriture <= fin,
        )
        .order_by(models.EcritureGrandLivre.date_ecriture)
        .all()
    )

    from devise_service import resolve_devise
    devise_fec = resolve_devise(db)
    output = io.StringIO()
    writer = csv.writer(output, delimiter="|")

    writer.writerow([
        "JournalCode", "JournalLib", "EcritureNum", "EcritureDate",
        "CompteNum", "CompteLib", "CompAuxNum", "CompAuxLib",
        "PieceRef", "PieceDate", "EcritureLib",
        "Debit", "Credit", "EcritureLet", "DateLet",
        "ValidDate", "Montantdevise", "Idevise",
    ])

    for ecriture in ecritures:
        date_str = ecriture.date_ecriture.strftime("%Y%m%d")
        for ligne in ecriture.lignes:
            writer.writerow([
                ecriture.journal.code if ecriture.journal else "",
                ecriture.journal.libelle if ecriture.journal else "",
                ecriture.reference,
                date_str,
                ligne.compte.numero if ligne.compte else "",
                ligne.compte.libelle if ligne.compte else "",
                "", "",
                ecriture.reference,
                date_str,
                (ligne.libelle or ecriture.libelle)[:100],
                f"{Decimal(str(ligne.debit)):.2f}".replace(".", ","),
                f"{Decimal(str(ligne.credit)):.2f}".replace(".", ","),
                "", "",
                date_str,
                "",
                devise_fec,
            ])

    output.seek(0)
    filename = f"FEC_{exercice}.txt"

    log_audit(
        db,
        user_id=current_user.id,
        action=models.ActionAudit.EXPORT,
        resource_type="Rapport",
        resource_id=str(exercice),
        details=f"Export FEC exercice {exercice} (format DGFiP)",
        ip_address=get_client_ip(http_request),
        commit=True,
    )

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
