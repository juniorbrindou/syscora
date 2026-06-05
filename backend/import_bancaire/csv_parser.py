import csv
import io
from decimal import Decimal, InvalidOperation
from typing import Union

from import_bancaire.service import ImportParseError, ParsedTransactionRow


def _decode(content: Union[str, bytes]) -> str:
    if isinstance(content, str):
        return content
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("latin-1")


def parse_csv(content: Union[str, bytes], compte_id: int) -> list[ParsedTransactionRow]:
    """Parse un relevé CSV (date_operation, date_valeur, libelle, montant, sens)."""
    text = _decode(content)
    if not text.strip():
        raise ImportParseError("Fichier CSV vide")

    sample = text[:2000]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)

    rows: list[ParsedTransactionRow] = []
    for i, row in enumerate(reader, start=2):
        try:
            ref = row.get("reference_banque", "").strip() or f"IMP-{compte_id}-{i}"

            montant_raw = row.get("montant", "0").replace(",", ".").replace(" ", "").replace("\xa0", "")
            montant = abs(Decimal(montant_raw))
            sens_raw = row.get("sens", "").strip().upper()
            if sens_raw not in ("DEBIT", "CREDIT"):
                sens_raw = "DEBIT" if Decimal(montant_raw) < 0 else "CREDIT"

            date_op = row.get("date_operation", "").strip()
            if not date_op:
                raise ValueError("date_operation manquante")

            rows.append(
                ParsedTransactionRow(
                    date_operation=date_op,
                    date_valeur=row.get("date_valeur", "").strip() or None,
                    libelle=row.get("libelle", "").strip()[:500] or "(sans libellé)",
                    montant=montant,
                    sens=sens_raw,
                    reference_banque=ref,
                    source_line=i,
                )
            )
        except (InvalidOperation, ValueError) as exc:
            raise ImportParseError(f"Ligne {i}: {exc}") from exc

    if not rows:
        raise ImportParseError("Aucune transaction trouvée dans le fichier CSV")

    return rows
