"""
Moteur de rapprochement bancaire (TICKET-006).

Convention sens banque ↔ comptabilité (compte 512) :
- Transaction DEBIT (sortie de banque) ↔ ligne GL créditée (credit > debit)
- Transaction CREDIT (entrée en banque) ↔ ligne GL débitée (debit > credit)
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session, joinedload

from ecritures_filtres import hors_a_nouveaux
import models
from plan_compte_service import get_active_plan, get_compte
from services.matching_scoring import (
    DEFAULT_MONTANT_TOLERANCE,
    ligne_montant,
    ligne_sens_comptable,
    sens_coherent,
    score_match,
    montant_coherent,
)


@dataclass
class MatchSuggestion:
    transaction_id: int
    ligne_ecriture_id: int
    score: float
    criteres: list[str]


@dataclass
class AutoMatchDetail:
    transaction_id: int
    ligne_ecriture_id: int
    score: float
    status: str  # matched | skipped


def _reconciled_ligne_ids(db: Session) -> set[int]:
    rows = db.query(models.RapprochementBancaire.ligne_ecriture_id).all()
    return {r[0] for r in rows}


def _reconciled_tx_ids(db: Session) -> set[int]:
    rows = db.query(models.RapprochementBancaire.transaction_id).all()
    return {r[0] for r in rows}


def get_unmatched_transactions(
    db: Session,
    compte_id: int,
    *,
    date_debut: str | None = None,
    date_fin: str | None = None,
) -> list[models.TransactionBancaire]:
    reconciled = _reconciled_tx_ids(db)
    q = db.query(models.TransactionBancaire).filter(
        models.TransactionBancaire.compte_bancaire_id == compte_id,
        models.TransactionBancaire.is_reconciled == False,  # noqa: E712
    )
    if date_debut:
        q = q.filter(models.TransactionBancaire.date_operation >= date_debut)
    if date_fin:
        q = q.filter(models.TransactionBancaire.date_operation <= date_fin)
    txs = q.all()
    if reconciled:
        txs = [t for t in txs if t.id not in reconciled]
    return txs


def get_unmatched_lignes(
    db: Session,
    compte_gl_id: int,
    *,
    date_debut: str | None = None,
    date_fin: str | None = None,
) -> list[tuple[models.LigneEcriture, models.EcritureGrandLivre]]:
    reconciled = _reconciled_ligne_ids(db)
    q = (
        db.query(models.LigneEcriture, models.EcritureGrandLivre)
        .join(models.EcritureGrandLivre, models.LigneEcriture.ecriture_id == models.EcritureGrandLivre.id)
        .filter(models.LigneEcriture.compte_id == compte_gl_id, hors_a_nouveaux())
    )
    if date_debut:
        q = q.filter(models.EcritureGrandLivre.date_ecriture >= date_debut)
    if date_fin:
        q = q.filter(models.EcritureGrandLivre.date_ecriture <= f"{date_fin}T23:59:59")
    rows = q.all()
    if reconciled:
        rows = [(lg, ec) for lg, ec in rows if lg.id not in reconciled]
    return rows


def compte_gl_cible(db: Session, compte: models.CompteBancaire) -> int:
    """Compte GL d'un compte bancaire : le sien s'il appartient au plan actif (deux banques restent distinctes),
    sinon le compte banque configuré du plan actif (compte bancaire créé sous un ancien plan)."""
    plan = get_active_plan(db)
    lie = db.get(models.CompteGeneral, compte.compte_gl_id)
    if lie and lie.chart_of_accounts == plan.value:
        return lie.id
    banque = get_compte(db, models.PlanCompteRole.BANQUE, plan=plan, required=False)
    return banque.id if banque else compte.compte_gl_id


def compute_suggestions(
    db: Session,
    compte: models.CompteBancaire,
    *,
    date_debut: str | None = None,
    date_fin: str | None = None,
    montant_tolerance: Decimal = DEFAULT_MONTANT_TOLERANCE,
) -> tuple[list[MatchSuggestion], int, int]:
    target_compte_id = compte_gl_cible(db, compte)

    txs = get_unmatched_transactions(db, compte.id, date_debut=date_debut, date_fin=date_fin)
    lignes = get_unmatched_lignes(db, target_compte_id, date_debut=date_debut, date_fin=date_fin)

    pairs: list[MatchSuggestion] = []
    for tx in txs:
        for ligne, ecriture in lignes:
            score, criteres = score_match(tx, ligne, ecriture, montant_tolerance=montant_tolerance)
            if score > 0:
                pairs.append(
                    MatchSuggestion(
                        transaction_id=tx.id,
                        ligne_ecriture_id=ligne.id,
                        score=score,
                        criteres=criteres,
                    )
                )

    pairs.sort(key=lambda p: p.score, reverse=True)

    used_tx: set[int] = set()
    used_lg: set[int] = set()
    suggestions: list[MatchSuggestion] = []
    for pair in pairs:
        if pair.score < 90 or "montant" not in pair.criteres:
            continue
        if pair.transaction_id in used_tx or pair.ligne_ecriture_id in used_lg:
            continue
        used_tx.add(pair.transaction_id)
        used_lg.add(pair.ligne_ecriture_id)
        suggestions.append(pair)

    unmatched_transactions = len(txs) - len(used_tx)
    unmatched_lignes = len(lignes) - len(used_lg)
    return suggestions, unmatched_transactions, unmatched_lignes


def apply_rapprochement(
    db: Session,
    tx: models.TransactionBancaire,
    ligne: models.LigneEcriture,
    *,
    score: float | None,
    mode: models.ModeRapprochement,
    user_id: int | None,
) -> models.RapprochementBancaire:
    tx.is_reconciled = True
    tx.ecriture_gl_id = ligne.ecriture_id
    rap = models.RapprochementBancaire(
        transaction_id=tx.id,
        ligne_ecriture_id=ligne.id,
        score=score,
        mode=mode,
        user_id=user_id,
    )
    db.add(rap)
    db.flush()
    return rap


def run_auto_rapprochement(
    db: Session,
    compte: models.CompteBancaire,
    *,
    score_min: float = 90.0,
    dry_run: bool = False,
    montant_tolerance: Decimal = DEFAULT_MONTANT_TOLERANCE,
    user_id: int | None = None,
) -> tuple[int, int, list[AutoMatchDetail]]:
    suggestions, _, _ = compute_suggestions(db, compte, montant_tolerance=montant_tolerance)
    matched = 0
    skipped = 0
    details: list[AutoMatchDetail] = []

    ligne_cache: dict[int, models.LigneEcriture] = {}
    tx_cache: dict[int, models.TransactionBancaire] = {}

    for sug in suggestions:
        if sug.score < score_min or "montant" not in sug.criteres:
            skipped += 1
            details.append(
                AutoMatchDetail(
                    transaction_id=sug.transaction_id,
                    ligne_ecriture_id=sug.ligne_ecriture_id,
                    score=sug.score,
                    status="skipped",
                )
            )
            continue

        tx = tx_cache.get(sug.transaction_id)
        if tx is None:
            tx = db.query(models.TransactionBancaire).filter(
                models.TransactionBancaire.id == sug.transaction_id
            ).first()
            tx_cache[sug.transaction_id] = tx

        ligne = ligne_cache.get(sug.ligne_ecriture_id)
        if ligne is None:
            ligne = (
                db.query(models.LigneEcriture)
                .options(joinedload(models.LigneEcriture.ecriture))
                .filter(models.LigneEcriture.id == sug.ligne_ecriture_id)
                .first()
            )
            ligne_cache[sug.ligne_ecriture_id] = ligne

        if not tx or not ligne:
            skipped += 1
            details.append(
                AutoMatchDetail(
                    transaction_id=sug.transaction_id,
                    ligne_ecriture_id=sug.ligne_ecriture_id,
                    score=sug.score,
                    status="skipped",
                )
            )
            continue

        if tx.is_reconciled or db.query(models.RapprochementBancaire).filter(
            models.RapprochementBancaire.transaction_id == tx.id
        ).first():
            skipped += 1
            details.append(
                AutoMatchDetail(
                    transaction_id=sug.transaction_id,
                    ligne_ecriture_id=sug.ligne_ecriture_id,
                    score=sug.score,
                    status="skipped",
                )
            )
            continue

        if db.query(models.RapprochementBancaire).filter(
            models.RapprochementBancaire.ligne_ecriture_id == ligne.id
        ).first():
            skipped += 1
            details.append(
                AutoMatchDetail(
                    transaction_id=sug.transaction_id,
                    ligne_ecriture_id=sug.ligne_ecriture_id,
                    score=sug.score,
                    status="skipped",
                )
            )
            continue

        if not montant_coherent(tx, ligne, montant_tolerance=montant_tolerance):
            skipped += 1
            details.append(
                AutoMatchDetail(
                    transaction_id=sug.transaction_id,
                    ligne_ecriture_id=sug.ligne_ecriture_id,
                    score=sug.score,
                    status="skipped",
                )
            )
            continue

        if not dry_run:
            apply_rapprochement(
                db, tx, ligne, score=sug.score, mode=models.ModeRapprochement.AUTO, user_id=user_id
            )

        matched += 1
        details.append(
            AutoMatchDetail(
                transaction_id=sug.transaction_id,
                ligne_ecriture_id=sug.ligne_ecriture_id,
                score=sug.score,
                status="matched",
            )
        )

    return matched, skipped, details
