"""Router rapports analytiques — TICKET-122 / 123 / 124 / 125."""
import calendar
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import List, Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

import schemas
from auth import get_current_user
from database import get_db
from export_service import (
    ExportFormat, balance_to_rows, budget_reel_to_rows, export_to_csv,
    export_to_xlsx, make_csv_response, make_xlsx_response, pnl_to_rows, _today_str,
)
from ecritures_filtres import hors_cloture
from models import (
    AxeAnalytique,
    Budget,
    CompteAnalytique,
    CompteGeneral,
    EcritureAnalytique,
    EcritureGrandLivre,
    LigneBudget,
    LigneEcriture,
    SensEcriture,
    TypeCompte,
    User,
)
from permissions import Permission, PermissionChecker

router = APIRouter(prefix="/rapports/analytique", tags=["Rapports analytiques"])

_require_rapports = PermissionChecker(Permission.RAPPORTS_READ)
_require_export = PermissionChecker(Permission.RAPPORTS_READ, Permission.EXPORT_READ)


class GroupePar(str, Enum):
    AXE = "AXE"
    SECTION = "SECTION"
    COMPTE = "COMPTE"


class Granularite(str, Enum):
    MOIS = "MOIS"
    TRIMESTRE = "TRIMESTRE"


def _d2(v: float) -> Decimal:
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ── Helpers période ───────────────────────────────────────────────────────────

def _mois_label(annee: int, mois: int) -> str:
    noms = ["", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
    return f"{noms[mois]} {annee}"


def _trim_label(annee: int, trim: int) -> str:
    return f"T{trim} {annee}"


def _periodes_mois(annee: int) -> list[tuple[str, datetime, datetime]]:
    result = []
    for m in range(1, 13):
        debut = datetime(annee, m, 1, tzinfo=timezone.utc)
        dernier = calendar.monthrange(annee, m)[1]
        fin = datetime(annee, m, dernier, 23, 59, 59, tzinfo=timezone.utc)
        result.append((_mois_label(annee, m), debut, fin))
    return result


def _periodes_trim(annee: int) -> list[tuple[str, datetime, datetime]]:
    result = []
    for t in range(1, 5):
        m_debut = (t - 1) * 3 + 1
        m_fin = t * 3
        debut = datetime(annee, m_debut, 1, tzinfo=timezone.utc)
        dernier = calendar.monthrange(annee, m_fin)[1]
        fin = datetime(annee, m_fin, dernier, 23, 59, 59, tzinfo=timezone.utc)
        result.append((_trim_label(annee, t), debut, fin))
    return result


def _realise_par_compte(
    db: Session,
    date_debut: datetime,
    date_fin: datetime,
    axe_id: Optional[int],
) -> dict[int, Decimal]:
    """Réalisé grand-livre par compte_id, filtré sur la période."""
    q = (
        db.query(
            LigneEcriture.compte_id,
            func.sum(LigneEcriture.debit).label("d"),
            func.sum(LigneEcriture.credit).label("c"),
        )
        .join(EcritureGrandLivre, LigneEcriture.ecriture_id == EcritureGrandLivre.id)
        .filter(
            EcritureGrandLivre.date_ecriture >= date_debut,
            EcritureGrandLivre.date_ecriture <= date_fin,
            hors_cloture(),
        )
        .group_by(LigneEcriture.compte_id)
    )
    result: dict[int, Decimal] = {}
    for row in q.all():
        result[row.compte_id] = _d2(float(row.d or 0) + float(row.c or 0))
    return result


# ── TICKET-122 : P&L analytique ───────────────────────────────────────────────

@router.get("/pnl", response_model=schemas.ApiResponse[schemas.PnlAnalytiqueData])
def rapport_pnl_analytique(
    date_debut: datetime = Query(...),
    date_fin: datetime = Query(...),
    axe_id: Optional[int] = Query(None),
    groupe_par: GroupePar = Query(GroupePar.AXE),
    db: Session = Depends(get_db),
    _: User = Depends(_require_rapports),
):
    if date_debut >= date_fin:
        raise HTTPException(422, "date_debut doit être antérieure à date_fin")

    q = (
        db.query(
            EcritureAnalytique.compte_id,
            EcritureAnalytique.axe_id,
            EcritureAnalytique.sens,
            func.sum(EcritureAnalytique.montant).label("montant"),
        )
        .filter(
            EcritureAnalytique.date_ecriture >= date_debut,
            EcritureAnalytique.date_ecriture <= date_fin,
        )
    )
    if axe_id is not None:
        q = q.filter(EcritureAnalytique.axe_id == axe_id)

    q = q.group_by(
        EcritureAnalytique.compte_id,
        EcritureAnalytique.axe_id,
        EcritureAnalytique.sens,
    )
    rows = q.all()

    data: dict[tuple, dict] = {}
    for row in rows:
        key = (row.compte_id, row.axe_id)
        if key not in data:
            data[key] = {"debit": Decimal("0"), "credit": Decimal("0"), "nb": 0}
        m = _d2(float(row.montant or 0))
        if row.sens == SensEcriture.DEBIT:
            data[key]["debit"] += m
        else:
            data[key]["credit"] += m
        data[key]["nb"] += 1

    lignes: List[schemas.PnlLigne] = []
    total_charges = Decimal("0")
    total_produits = Decimal("0")
    nb_total = 0

    for (compte_id, a_id), vals in data.items():
        compte = db.get(CompteAnalytique, compte_id)
        if not compte:
            continue
        axe = db.get(AxeAnalytique, a_id) if a_id else None

        debit = vals["debit"]
        credit = vals["credit"]
        nb_total += vals["nb"]

        # net signé, sans écrêtage : un crédit sur un compte de charge (ristourne) vient en déduction de la charge
        if compte.type == TypeCompte.CHARGE:
            charges = debit - credit
            produits = Decimal("0")
            solde = -charges
        elif compte.type == TypeCompte.PRODUIT:
            produits = credit - debit
            charges = Decimal("0")
            solde = produits
        else:
            charges = Decimal("0")
            produits = Decimal("0")
            solde = Decimal("0")

        total_charges += charges
        total_produits += produits

        lignes.append(schemas.PnlLigne(
            axe_id=a_id,
            axe_code=axe.code if axe else None,
            axe_nom=axe.libelle if axe else None,
            compte_id=compte_id,
            compte_code=compte.code,
            compte_nom=compte.libelle,
            compte_type=compte.type.value,
            total_debit=debit,
            total_credit=credit,
            charges=charges,
            produits=produits,
            solde=solde,
        ))

    lignes.sort(key=lambda l: (l.axe_code or "", l.compte_code))

    result_data = schemas.PnlAnalytiqueData(
        date_debut=date_debut,
        date_fin=date_fin,
        lignes=lignes,
        totaux=schemas.PnlTotaux(
            total_charges=total_charges,
            total_produits=total_produits,
            resultat_net=total_produits - total_charges,
        ),
        nb_ecritures=nb_total,
    )
    return schemas.ApiResponse(data=result_data)


# ── TICKET-125 : Export P&L ───────────────────────────────────────────────────

@router.get("/pnl/export")
def export_pnl_analytique(
    date_debut: datetime = Query(...),
    date_fin: datetime = Query(...),
    axe_id: Optional[int] = Query(None),
    groupe_par: GroupePar = Query(GroupePar.AXE),
    format: ExportFormat = Query(ExportFormat.XLSX),
    db: Session = Depends(get_db),
    user: User = Depends(_require_export),
):
    data = rapport_pnl_analytique(date_debut, date_fin, axe_id, groupe_par, db, user).data
    cols, rows = pnl_to_rows(data.lignes)
    filename = f"syscora-pnl-{_today_str()}.{format.value}"
    if format == ExportFormat.CSV:
        return make_csv_response(export_to_csv(cols, rows), filename)
    totaux = ["TOTAL", "", "", "", "", "",
              float(data.totaux.total_charges),
              float(data.totaux.total_produits),
              float(data.totaux.resultat_net)]
    return make_xlsx_response(export_to_xlsx("P&L analytique", cols, rows, totaux), filename)


# ── TICKET-123 : Balance analytique ───────────────────────────────────────────

@router.get("/balance", response_model=schemas.ApiResponse[schemas.BalanceAnalytiqueData])
def balance_analytique(
    date_debut: datetime = Query(...),
    date_fin: datetime = Query(...),
    axe_id: Optional[int] = Query(None),
    compte_type: Optional[TypeCompte] = Query(None),
    avec_solde_nul: bool = Query(False),
    db: Session = Depends(get_db),
    _: User = Depends(_require_rapports),
):
    if date_debut >= date_fin:
        raise HTTPException(422, "date_debut doit être antérieure à date_fin")

    q = (
        db.query(
            EcritureAnalytique.compte_id,
            EcritureAnalytique.axe_id,
            EcritureAnalytique.sens,
            func.sum(EcritureAnalytique.montant).label("montant"),
            func.count(EcritureAnalytique.id).label("nb"),
        )
        .filter(
            EcritureAnalytique.date_ecriture >= date_debut,
            EcritureAnalytique.date_ecriture <= date_fin,
        )
    )
    if axe_id is not None:
        q = q.filter(EcritureAnalytique.axe_id == axe_id)

    q = q.group_by(
        EcritureAnalytique.compte_id,
        EcritureAnalytique.axe_id,
        EcritureAnalytique.sens,
    )
    rows = q.all()

    agg: dict[tuple, dict] = {}
    for row in rows:
        key = (row.compte_id, row.axe_id)
        if key not in agg:
            agg[key] = {"debit": Decimal("0"), "credit": Decimal("0"), "nb": 0}
        m = _d2(float(row.montant or 0))
        if row.sens == SensEcriture.DEBIT:
            agg[key]["debit"] += m
        else:
            agg[key]["credit"] += m
        agg[key]["nb"] += int(row.nb)

    lignes: List[schemas.BalanceAnalytiqueLigne] = []
    total_debit = Decimal("0")
    total_credit = Decimal("0")

    for (compte_id, a_id), vals in agg.items():
        compte = db.get(CompteAnalytique, compte_id)
        if not compte:
            continue
        if compte_type is not None and compte.type != compte_type:
            continue
        axe = db.get(AxeAnalytique, a_id) if a_id else None

        d = vals["debit"]
        c = vals["credit"]
        solde = d - c

        if not avec_solde_nul and solde == 0:
            continue

        total_debit += d
        total_credit += c

        lignes.append(schemas.BalanceAnalytiqueLigne(
            compte_id=compte_id,
            compte_code=compte.code,
            compte_nom=compte.libelle,
            compte_type=compte.type.value,
            axe_id=a_id,
            axe_code=axe.code if axe else None,
            solde_debit_cumul=d,
            solde_credit_cumul=c,
            solde_net=solde,
            nb_ecritures=vals["nb"],
        ))

    lignes.sort(key=lambda l: (l.compte_code, l.axe_code or ""))

    equilibre = abs(total_debit - total_credit) < Decimal("0.01")
    result_data = schemas.BalanceAnalytiqueData(
        lignes=lignes,
        totaux=schemas.BalanceTotaux(
            total_debit=total_debit,
            total_credit=total_credit,
            equilibre=equilibre,
        ),
    )
    return schemas.ApiResponse(data=result_data)


# ── TICKET-125 : Export balance ───────────────────────────────────────────────

@router.get("/balance/export")
def export_balance_analytique(
    date_debut: datetime = Query(...),
    date_fin: datetime = Query(...),
    axe_id: Optional[int] = Query(None),
    compte_type: Optional[TypeCompte] = Query(None),
    avec_solde_nul: bool = Query(False),
    format: ExportFormat = Query(ExportFormat.XLSX),
    db: Session = Depends(get_db),
    user: User = Depends(_require_export),
):
    data = balance_analytique(date_debut, date_fin, axe_id, compte_type, avec_solde_nul, db, user).data
    cols, rows = balance_to_rows(data.lignes)
    filename = f"syscora-balance-{_today_str()}.{format.value}"
    if format == ExportFormat.CSV:
        return make_csv_response(export_to_csv(cols, rows), filename)
    totaux = ["TOTAL", "", "", "",
              float(data.totaux.total_debit),
              float(data.totaux.total_credit),
              float(data.totaux.total_debit - data.totaux.total_credit),
              ""]
    return make_xlsx_response(export_to_xlsx("Balance analytique", cols, rows, totaux), filename)


# ── TICKET-124 : Budget vs Réel multi-périodes ────────────────────────────────

def _realise_periode(
    db: Session,
    date_debut: datetime,
    date_fin: datetime,
) -> dict[int, Decimal]:
    """Retourne {compte_general_id: montant_realise} sur la période (GL)."""
    rows = (
        db.query(
            LigneEcriture.compte_id,
            func.sum(LigneEcriture.debit).label("d"),
            func.sum(LigneEcriture.credit).label("c"),
        )
        .join(EcritureGrandLivre, LigneEcriture.ecriture_id == EcritureGrandLivre.id)
        .filter(
            EcritureGrandLivre.date_ecriture >= date_debut,
            EcritureGrandLivre.date_ecriture <= date_fin,
            hors_cloture(),
        )
        .group_by(LigneEcriture.compte_id)
        .all()
    )
    result: dict[int, Decimal] = {}
    for row in rows:
        compte = db.get(CompteGeneral, row.compte_id)
        if compte and compte.numero.startswith("6"):
            result[row.compte_id] = _d2(float(row.d or 0))
    return result


def _budget_actif(db: Session, annee: int) -> Optional[Budget]:
    return (
        db.query(Budget)
        .filter(Budget.exercice == annee, Budget.is_locked == False)  # noqa: E712
        .order_by(Budget.id.desc())
        .first()
    )


@router.get("/budget-reel", response_model=schemas.ApiResponse[schemas.BudgetReelData])
def budget_reel_multi_periodes(
    annee: int = Query(..., ge=2000, le=2100),
    budget_id: Optional[int] = Query(None),
    axe_id: Optional[int] = Query(None),
    granularite: Granularite = Query(Granularite.MOIS),
    db: Session = Depends(get_db),
    _: User = Depends(_require_rapports),
):
    budget = db.get(Budget, budget_id) if budget_id else _budget_actif(db, annee)

    prevu_par_compte: dict[int, Decimal] = {}
    if budget:
        for lb in budget.lignes:
            if axe_id is not None and lb.axe_id != axe_id:
                continue
            prevu_par_compte[lb.compte_id] = prevu_par_compte.get(lb.compte_id, Decimal("0")) + _d2(float(lb.montant_prevu))

    periodes_def = _periodes_mois(annee) if granularite == Granularite.MOIS else _periodes_trim(annee)
    nb_periodes = len(periodes_def)

    periodes: List[schemas.BudgetReelPeriode] = []
    cumul_prevu = Decimal("0") if budget else None
    cumul_realise = Decimal("0")

    for label, debut, fin in periodes_def:
        realise_dict = _realise_periode(db, debut, fin)
        realise_total = sum(realise_dict.values(), Decimal("0"))

        if budget and prevu_par_compte:
            prevu_total = sum(prevu_par_compte.values()) / nb_periodes
        else:
            prevu_total = None

        ecart = (realise_total - prevu_total) if prevu_total is not None else None
        taux: Optional[float] = None
        if prevu_total and prevu_total != 0:
            taux = round(float(realise_total / prevu_total * 100), 1)

        comptes_lignes: List[schemas.BudgetReelCompte] = []
        all_compte_ids = set(realise_dict.keys()) | (set(prevu_par_compte.keys()) if budget else set())
        for cid in sorted(all_compte_ids):
            c = db.get(CompteGeneral, cid)
            if not c:
                continue
            pv = (_d2(float(prevu_par_compte.get(cid, 0))) / nb_periodes) if budget else None
            rv = realise_dict.get(cid, Decimal("0"))
            comptes_lignes.append(schemas.BudgetReelCompte(
                compte_code=c.numero,
                compte_nom=c.libelle,
                prevu=pv,
                realise=rv,
                ecart=(rv - pv) if pv is not None else None,
            ))

        periodes.append(schemas.BudgetReelPeriode(
            label=label,
            date_debut=debut,
            date_fin=fin,
            prevu=prevu_total,
            realise=realise_total,
            ecart=ecart,
            taux_realisation=taux,
            comptes=comptes_lignes,
        ))

        cumul_realise += realise_total
        if cumul_prevu is not None and prevu_total is not None:
            cumul_prevu += prevu_total

    cumul_ecart = (cumul_realise - cumul_prevu) if cumul_prevu is not None else None
    cumul_taux: Optional[float] = None
    if cumul_prevu and cumul_prevu != 0:
        cumul_taux = round(float(cumul_realise / cumul_prevu * 100), 1)

    result_data = schemas.BudgetReelData(
        annee=annee,
        budget_nom=budget.libelle if budget else None,
        periodes=periodes,
        cumul=schemas.BudgetReelCumul(
            prevu=cumul_prevu,
            realise=cumul_realise,
            ecart=cumul_ecart,
            taux_realisation=cumul_taux,
        ),
    )
    return schemas.ApiResponse(data=result_data)


# ── TICKET-125 : Export budget vs réel ────────────────────────────────────────

@router.get("/budget-reel/export")
def export_budget_reel(
    annee: int = Query(..., ge=2000, le=2100),
    budget_id: Optional[int] = Query(None),
    axe_id: Optional[int] = Query(None),
    granularite: Granularite = Query(Granularite.MOIS),
    db: Session = Depends(get_db),
    user: User = Depends(_require_export),
):
    data = budget_reel_multi_periodes(annee, budget_id, axe_id, granularite, db, user).data
    cols, rows = budget_reel_to_rows(data.periodes)
    filename = f"syscora-budget-reel-{_today_str()}.xlsx"
    totaux = ["CUMUL",
              float(data.cumul.prevu) if data.cumul.prevu is not None else "",
              float(data.cumul.realise),
              float(data.cumul.ecart) if data.cumul.ecart is not None else "",
              data.cumul.taux_realisation if data.cumul.taux_realisation is not None else ""]
    return make_xlsx_response(export_to_xlsx(f"Budget vs Réel {annee}", cols, rows, totaux), filename)


@router.get("/evolution-n-n1", response_model=schemas.ApiResponse[schemas.EvolutionNn1Data])
def evolution_n_n1(
    annee: int = Query(..., ge=2000, le=2100),
    axe_id: Optional[int] = Query(None),
    granularite: Granularite = Query(Granularite.MOIS),
    db: Session = Depends(get_db),
    _: User = Depends(_require_rapports),
):
    periodes_n = _periodes_mois(annee) if granularite == Granularite.MOIS else _periodes_trim(annee)
    periodes_n1 = _periodes_mois(annee - 1) if granularite == Granularite.MOIS else _periodes_trim(annee - 1)

    result_periodes: List[schemas.EvolutionPeriode] = []
    for (label, debut_n, fin_n), (_, debut_n1, fin_n1) in zip(periodes_n, periodes_n1):
        realise_n = sum(_realise_periode(db, debut_n, fin_n).values(), Decimal("0"))
        realise_n1 = sum(_realise_periode(db, debut_n1, fin_n1).values(), Decimal("0"))
        ecart = realise_n - realise_n1
        variation: Optional[float] = None
        if realise_n1 != 0:
            variation = round(float(ecart / realise_n1 * 100), 1)

        result_periodes.append(schemas.EvolutionPeriode(
            label=label,
            date_debut=debut_n,
            date_fin=fin_n,
            realise_n=realise_n,
            realise_n1=realise_n1,
            ecart=ecart,
            variation_pct=variation,
        ))

    return schemas.ApiResponse(data=schemas.EvolutionNn1Data(annee=annee, periodes=result_periodes))
