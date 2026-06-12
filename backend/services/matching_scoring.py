"""Calcul du score de rapprochement entre une transaction bancaire et une ligne GL."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from difflib import SequenceMatcher

import models

DEFAULT_MONTANT_TOLERANCE = Decimal("0.01")
DATE_TOLERANCE_DAYS = 3
LIBELLE_SIMILARITY_THRESHOLD = 0.6

SCORE_MONTANT = 40
SCORE_SENS = 20
SCORE_DATE = 20
SCORE_LIBELLE = 20


def ligne_montant(ligne: models.LigneEcriture) -> Decimal:
    return abs(Decimal(str(ligne.debit)) - Decimal(str(ligne.credit)))


def ligne_sens_comptable(ligne: models.LigneEcriture) -> str:
    if Decimal(str(ligne.debit)) > Decimal(str(ligne.credit)):
        return "DEBIT"
    return "CREDIT"


def sens_coherent(tx_sens: str, ligne: models.LigneEcriture) -> bool:
    """Vérifie la cohérence sens relevé bancaire vs mouvement compte 512."""
    lg_sens = ligne_sens_comptable(ligne)
    if tx_sens == "DEBIT":
        return lg_sens == "CREDIT"
    return lg_sens == "DEBIT"


def _parse_date(value: str | datetime) -> date:
    if isinstance(value, datetime):
        return value.date()
    return datetime.strptime(value[:10], "%Y-%m-%d").date()


def _libelle_similarity(a: str, b: str) -> float:
    a_norm = (a or "").lower().strip()
    b_norm = (b or "").lower().strip()
    if not a_norm or not b_norm:
        return 0.0
    seq_ratio = SequenceMatcher(None, a_norm, b_norm).ratio()
    tokens_a = set(a_norm.split())
    tokens_b = set(b_norm.split())
    if tokens_a and tokens_b:
        token_ratio = len(tokens_a & tokens_b) / len(tokens_a | tokens_b)
        return max(seq_ratio, token_ratio)
    return seq_ratio


def _ligne_libelle(ligne: models.LigneEcriture, ecriture: models.EcritureGrandLivre) -> str:
    return (ligne.libelle or ecriture.libelle or "").strip()


def score_match(
    tx: models.TransactionBancaire,
    ligne: models.LigneEcriture,
    ecriture: models.EcritureGrandLivre,
    *,
    montant_tolerance: Decimal = DEFAULT_MONTANT_TOLERANCE,
) -> tuple[float, list[str]]:
    criteres: list[str] = []
    score = 0.0

    tx_montant = Decimal(str(tx.montant))
    lg_montant = ligne_montant(ligne)
    if abs(tx_montant - lg_montant) <= montant_tolerance:
        score += SCORE_MONTANT
        criteres.append("montant")

    if sens_coherent(tx.sens, ligne):
        score += SCORE_SENS
        criteres.append("sens")

    tx_date = _parse_date(tx.date_operation)
    ecriture_date = _parse_date(ecriture.date_ecriture)
    if abs((tx_date - ecriture_date).days) <= DATE_TOLERANCE_DAYS:
        score += SCORE_DATE
        criteres.append("date")

    similarity = _libelle_similarity(tx.libelle, _ligne_libelle(ligne, ecriture))
    if similarity >= LIBELLE_SIMILARITY_THRESHOLD:
        score += SCORE_LIBELLE
        criteres.append("libelle")

    return score, criteres


def montant_coherent(
    tx: models.TransactionBancaire,
    ligne: models.LigneEcriture,
    *,
    montant_tolerance: Decimal = DEFAULT_MONTANT_TOLERANCE,
) -> bool:
    tx_montant = Decimal(str(tx.montant))
    lg_montant = ligne_montant(ligne)
    return abs(tx_montant - lg_montant) <= montant_tolerance
