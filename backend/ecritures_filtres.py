"""Filtres sur les écritures de fin d'exercice.

La clôture passe deux écritures : l'une solde les comptes de charges et produits (journal CLOTURE),
l'autre rouvre les comptes de bilan au 1er janvier (journal AN). Selon l'état demandé, il faut les ignorer.
"""
from sqlalchemy import select

import models

JOURNAL_CLOTURE = "CLOTURE"
JOURNAL_AN = "AN"


def _hors(code: str):
    return models.EcritureGrandLivre.journal_id.notin_(select(models.Journal.id).where(models.Journal.code == code))


def hors_cloture():
    """Comptes de résultat : sans l'écriture qui les solde."""
    return _hors(JOURNAL_CLOTURE)


def hors_a_nouveaux():
    """États cumulés depuis l'origine (bilan, rapprochement) : sans les à-nouveaux, déjà portés par l'historique."""
    return _hors(JOURNAL_AN)
