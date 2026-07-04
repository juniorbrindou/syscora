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


@router.get("/kpis", response_model=schemas.ApiResponse[schemas.KPIResponse])
def get_kpis(db: Session = Depends(get_db), _=Depends(get_current_user)):
    ecritures = db.query(models.EcritureAnalytique).all()

    total_charges = 0.0
    total_produits = 0.0

    today = date.today()
    cur_start, cur_end = _month_bounds(today.year, today.month)
    prev_year, prev_month = _previous_month(today.year, today.month)
    prev_start, prev_end = _month_bounds(prev_year, prev_month)

    charges_cur = charges_prev = produits_cur = produits_prev = 0.0
    nb_ecritures_cur = nb_ecritures_prev = 0

    for e in ecritures:
        compte = db.query(models.CompteAnalytique).filter(models.CompteAnalytique.id == e.compte_id).first()
        if not compte:
            continue
        montant = e.montant if e.sens == models.SensEcriture.DEBIT else -e.montant

        e_date = e.date_ecriture.date() if hasattr(e.date_ecriture, "date") else e.date_ecriture
        in_cur_month = cur_start <= e_date < cur_end
        in_prev_month = prev_start <= e_date < prev_end
        if in_cur_month:
            nb_ecritures_cur += 1
        elif in_prev_month:
            nb_ecritures_prev += 1

        if compte.type == models.TypeCompte.CHARGE:
            total_charges += montant
            if in_cur_month:
                charges_cur += montant
            elif in_prev_month:
                charges_prev += montant
        elif compte.type == models.TypeCompte.PRODUIT:
            produit_montant = abs(montant) if e.sens == models.SensEcriture.CREDIT else -montant
            total_produits += produit_montant
            if in_cur_month:
                produits_cur += produit_montant
            elif in_prev_month:
                produits_prev += produit_montant

    resultat_cur = produits_cur - charges_cur
    resultat_prev = produits_prev - charges_prev

    nb_axes_actifs = db.query(models.AxeAnalytique).filter(models.AxeAnalytique.is_active == True).count()

    kpis = schemas.KPIResponse(
        total_charges=round(total_charges, 2),
        total_produits=round(total_produits, 2),
        resultat=round(total_produits - total_charges, 2),
        nb_ecritures=len(ecritures),
        nb_axes_actifs=nb_axes_actifs,
        trend_charges=_trend_pct(charges_cur, charges_prev),
        trend_produits=_trend_pct(produits_cur, produits_prev),
        trend_resultat=_trend_pct(resultat_cur, resultat_prev),
        trend_ecritures=_trend_pct(nb_ecritures_cur, nb_ecritures_prev),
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


@router.get("/evolution", response_model=schemas.ApiResponse[List[schemas.EvolutionItem]])
def get_evolution(
    granularite: Granularite = Query(Granularite.MOIS),
    annee: Optional[int] = Query(None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Évolution des charges/produits — 12 mois ou 4 trimestres d'une année donnée,
    ou toutes les années confondues si granularite=ANNEE."""
    ecritures = db.query(models.EcritureAnalytique).all()
    comptes = {c.id: c for c in db.query(models.CompteAnalytique).all()}

    monthly: dict[tuple[int, int], dict[str, float]] = defaultdict(lambda: {"charges": 0.0, "produits": 0.0})
    for e in ecritures:
        compte = comptes.get(e.compte_id)
        if not compte:
            continue
        montant = e.montant if e.sens == models.SensEcriture.DEBIT else -e.montant
        key = (e.date_ecriture.year, e.date_ecriture.month)
        if compte.type == models.TypeCompte.CHARGE:
            monthly[key]["charges"] += montant
        elif compte.type == models.TypeCompte.PRODUIT:
            monthly[key]["produits"] += abs(montant) if e.sens == models.SensEcriture.CREDIT else -montant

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
