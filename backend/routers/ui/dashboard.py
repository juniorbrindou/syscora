from collections import defaultdict
from datetime import date
from enum import Enum
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

import models
import schemas
from auth import get_current_user
from database import get_db

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


class Granularite(str, Enum):
    MOIS = "MOIS"
    TRIMESTRE = "TRIMESTRE"
    ANNEE = "ANNEE"


_MOIS_LABELS = ["", "Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]


def _mois_label(annee: int, mois: int) -> str:
    return f"{_MOIS_LABELS[mois]} {annee}"


def _trim_label(annee: int, trim: int) -> str:
    return f"T{trim} {annee}"


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    """Retourne [début, début du mois suivant[ pour un mois donné."""
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _previous_month(year: int, month: int) -> tuple[int, int]:
    return (year - 1, 12) if month == 1 else (year, month - 1)


def _trend_pct(current: float, previous: float) -> Optional[float]:
    """% de variation vs la période précédente. None si non comparable (mois précédent vide)."""
    if previous == 0:
        return None
    return round((current - previous) / abs(previous) * 100, 1)


def _mouvements_gl(db: Session) -> list[tuple[date, bool, float]]:
    """Lignes du grand livre (tous plans comptables confondus) sur comptes de charges/produits :
    (date, est_charge, montant signé en faveur du type : débit-crédit pour une charge, crédit-débit pour un produit).
    Même source que la balance et le compte de résultat."""
    rows = (
        db.query(
            models.EcritureGrandLivre.date_ecriture,
            models.CompteGeneral.type,
            models.LigneEcriture.debit,
            models.LigneEcriture.credit,
        )
        .join(models.EcritureGrandLivre, models.LigneEcriture.ecriture_id == models.EcritureGrandLivre.id)
        .join(models.CompteGeneral, models.LigneEcriture.compte_id == models.CompteGeneral.id)
        .filter(
            models.CompteGeneral.type.in_([models.TypeCompteGeneral.CHARGE, models.TypeCompteGeneral.PRODUIT]),
        )
        .all()
    )
    out = []
    for d, t, debit, credit in rows:
        est_charge = t == models.TypeCompteGeneral.CHARGE
        net = float(debit or 0) - float(credit or 0)
        out.append((d.date() if hasattr(d, "date") else d, est_charge, net if est_charge else -net))
    return out


@router.get("/kpis", response_model=schemas.ApiResponse[schemas.KPIResponse])
def get_kpis(
    annee: Optional[int] = Query(None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Totaux de l'exercice (année civile) issus du grand livre, identiques à la balance."""
    today = date.today()
    annee = annee or today.year
    cur_start, cur_end = _month_bounds(today.year, today.month)
    prev_year, prev_month = _previous_month(today.year, today.month)
    prev_start, prev_end = _month_bounds(prev_year, prev_month)

    total_charges = total_produits = 0.0
    charges_cur = charges_prev = produits_cur = produits_prev = 0.0

    for d, est_charge, montant in _mouvements_gl(db):
        if d.year == annee:
            if est_charge:
                total_charges += montant
            else:
                total_produits += montant
        if cur_start <= d < cur_end:
            if est_charge:
                charges_cur += montant
            else:
                produits_cur += montant
        elif prev_start <= d < prev_end:
            if est_charge:
                charges_prev += montant
            else:
                produits_prev += montant

    ecritures_gl = db.query(models.EcritureGrandLivre.date_ecriture).all()
    dates = [(r[0].date() if hasattr(r[0], "date") else r[0]) for r in ecritures_gl]
    nb_ecritures = sum(1 for d in dates if d.year == annee)
    nb_cur = sum(1 for d in dates if cur_start <= d < cur_end)
    nb_prev = sum(1 for d in dates if prev_start <= d < prev_end)

    nb_axes_actifs = db.query(models.AxeAnalytique).filter(models.AxeAnalytique.is_active == True).count()

    kpis = schemas.KPIResponse(
        total_charges=round(total_charges, 2),
        total_produits=round(total_produits, 2),
        resultat=round(total_produits - total_charges, 2),
        nb_ecritures=nb_ecritures,
        nb_axes_actifs=nb_axes_actifs,
        trend_charges=_trend_pct(charges_cur, charges_prev),
        trend_produits=_trend_pct(produits_cur, produits_prev),
        trend_resultat=_trend_pct(produits_cur - charges_cur, produits_prev - charges_prev),
        trend_ecritures=_trend_pct(nb_cur, nb_prev),
    )
    return schemas.ApiResponse[schemas.KPIResponse](data=kpis)


@router.get("/repartition", response_model=schemas.ApiResponse[List[schemas.RepartitionItem]])
def get_repartition(db: Session = Depends(get_db), _=Depends(get_current_user)):
    """Répartition des montants par axe analytique."""
    ecritures = (
        db.query(models.EcritureAnalytique)
        .join(models.AxeAnalytique, models.EcritureAnalytique.axe_id == models.AxeAnalytique.id)
        .all()
    )

    aggregation: dict[int, dict] = defaultdict(lambda: {"libelle": "", "type": "", "montant": 0.0})
    for e in ecritures:
        axe = db.query(models.AxeAnalytique).filter(models.AxeAnalytique.id == e.axe_id).first()
        if not axe:
            continue
        aggregation[e.axe_id]["libelle"] = axe.libelle
        aggregation[e.axe_id]["type"] = axe.type.value
        aggregation[e.axe_id]["montant"] += e.montant

    items = [
        schemas.RepartitionItem(axe=v["libelle"], type=v["type"], montant=round(v["montant"], 2))
        for v in aggregation.values()
        if v["montant"] > 0
    ]
    return schemas.ApiResponse[List[schemas.RepartitionItem]](data=items)


@router.get("/repartition-charges", response_model=schemas.ApiResponse[List[schemas.RepartitionChargeItem]])
def get_repartition_charges(
    annee: Optional[int] = Query(None, ge=2000, le=2100),
    top: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Charges de l'exercice par compte du grand livre (mêmes lignes que les totaux des KPI) ;
    les comptes au-delà du `top` sont regroupés sous « Autres »."""
    annee = annee or date.today().year
    rows = (
        db.query(
            models.CompteGeneral.numero,
            models.CompteGeneral.libelle,
            models.EcritureGrandLivre.date_ecriture,
            models.LigneEcriture.debit,
            models.LigneEcriture.credit,
        )
        .join(models.EcritureGrandLivre, models.LigneEcriture.ecriture_id == models.EcritureGrandLivre.id)
        .join(models.CompteGeneral, models.LigneEcriture.compte_id == models.CompteGeneral.id)
        .filter(models.CompteGeneral.type == models.TypeCompteGeneral.CHARGE)
        .all()
    )
    par_compte: dict[str, list] = {}
    for numero, libelle, d, debit, credit in rows:
        if (d.date() if hasattr(d, "date") else d).year != annee:
            continue
        entree = par_compte.setdefault(numero, [libelle, 0.0])
        entree[1] += float(debit or 0) - float(credit or 0)

    tries = sorted(((n, v[0], v[1]) for n, v in par_compte.items() if v[1] > 0), key=lambda x: -x[2])
    items = [schemas.RepartitionChargeItem(compte=n, libelle=l, montant=round(m, 2)) for n, l, m in tries[:top]]
    reste = sum(m for _, _, m in tries[top:])
    if reste > 0:
        items.append(schemas.RepartitionChargeItem(compte="", libelle="Autres", montant=round(reste, 2)))
    return schemas.ApiResponse[List[schemas.RepartitionChargeItem]](data=items)


@router.get("/dernieres-ecritures", response_model=schemas.ApiResponse[List[schemas.DerniereEcritureItem]])
def get_dernieres_ecritures(
    limit: int = Query(8, ge=1, le=50),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Dernières écritures du grand livre (montant = total débit de la pièce)."""
    ecritures = (
        db.query(models.EcritureGrandLivre)
        .order_by(models.EcritureGrandLivre.date_ecriture.desc(), models.EcritureGrandLivre.id.desc())
        .limit(limit)
        .all()
    )
    items = [
        schemas.DerniereEcritureItem(
            id=e.id, reference=e.reference, date_ecriture=e.date_ecriture, libelle=e.libelle,
            journal=e.journal.code if e.journal else "",
            montant=round(sum(float(l.debit or 0) for l in e.lignes), 2),
        )
        for e in ecritures
    ]
    return schemas.ApiResponse[List[schemas.DerniereEcritureItem]](data=items)


@router.get("/evolution", response_model=schemas.ApiResponse[List[schemas.EvolutionItem]])
def get_evolution(
    granularite: Granularite = Query(Granularite.MOIS),
    annee: Optional[int] = Query(None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Évolution des charges/produits — 12 mois ou 4 trimestres d'une année donnée,
    ou toutes les années confondues si granularite=ANNEE."""
    monthly: dict[tuple[int, int], dict[str, float]] = defaultdict(lambda: {"charges": 0.0, "produits": 0.0})
    for d, est_charge, montant in _mouvements_gl(db):
        monthly[(d.year, d.month)]["charges" if est_charge else "produits"] += montant

    result: List[schemas.EvolutionItem] = []

    if granularite == Granularite.ANNEE:
        yearly: dict[int, dict[str, float]] = defaultdict(lambda: {"charges": 0.0, "produits": 0.0})
        for (y, _m), v in monthly.items():
            yearly[y]["charges"] += v["charges"]
            yearly[y]["produits"] += v["produits"]
        for y, v in sorted(yearly.items()):
            result.append(schemas.EvolutionItem(mois=str(y), charges=round(v["charges"], 2), produits=round(v["produits"], 2)))
        return schemas.ApiResponse[List[schemas.EvolutionItem]](data=result)

    target_year = annee or date.today().year

    if granularite == Granularite.TRIMESTRE:
        for t in range(1, 5):
            charges = produits = 0.0
            for m in range((t - 1) * 3 + 1, t * 3 + 1):
                v = monthly.get((target_year, m))
                if v:
                    charges += v["charges"]
                    produits += v["produits"]
            result.append(schemas.EvolutionItem(mois=_trim_label(target_year, t), charges=round(charges, 2), produits=round(produits, 2)))
    else:
        for m in range(1, 13):
            v = monthly.get((target_year, m), {"charges": 0.0, "produits": 0.0})
            result.append(schemas.EvolutionItem(mois=_mois_label(target_year, m), charges=round(v["charges"], 2), produits=round(v["produits"], 2)))

    return schemas.ApiResponse[List[schemas.EvolutionItem]](data=result)
