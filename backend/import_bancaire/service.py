from dataclasses import dataclass
from decimal import Decimal
from typing import Optional, TypedDict

from sqlalchemy.orm import Session

import models


class ImportParseError(ValueError):
    """Erreur de format lors du parsing d'un relevé bancaire."""


@dataclass
class ParsedTransactionRow:
    date_operation: str
    date_valeur: Optional[str]
    libelle: str
    montant: Decimal
    sens: str
    reference_banque: str
    source_line: Optional[int] = None


class ImportStats(TypedDict):
    imported: int
    skipped: int
    errors: list[str]


def import_transactions(
    db: Session,
    compte_id: int,
    rows: list[ParsedTransactionRow],
) -> ImportStats:
    """Insère les transactions parsées avec dédoublonnage sur (compte_id, reference_banque)."""
    imported = 0
    skipped = 0
    errors: list[str] = []

    for row in rows:
        line_label = f"Ligne {row.source_line}" if row.source_line else "Transaction"
        try:
            if db.query(models.TransactionBancaire).filter(
                models.TransactionBancaire.reference_banque == row.reference_banque,
                models.TransactionBancaire.compte_bancaire_id == compte_id,
            ).first():
                skipped += 1
                continue

            tx = models.TransactionBancaire(
                compte_bancaire_id=compte_id,
                date_operation=row.date_operation,
                date_valeur=row.date_valeur,
                libelle=row.libelle[:500],
                montant=row.montant,
                sens=row.sens,
                reference_banque=row.reference_banque,
            )
            db.add(tx)
            imported += 1
        except Exception as exc:
            errors.append(f"{line_label}: {exc}")

    return {"imported": imported, "skipped": skipped, "errors": errors[:10]}
