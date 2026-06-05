import hashlib
import re
from decimal import Decimal, InvalidOperation
from typing import Union

from import_bancaire.service import ImportParseError, ParsedTransactionRow

_TAG_LINE_RE = re.compile(r"^:([0-9]{2}[A-Z]?):(.*)$")
_FIELD_61_RE = re.compile(
    r"^(?P<value_date>\d{6})"
    r"(?:(?P<entry_date>\d{4}))?"
    r"(?P<dc>[CD])"
    r"(?P<amount>[0-9,\.]+)"
    r"(?P<rest>.*)$"
)


def _decode(content: Union[str, bytes]) -> str:
    if isinstance(content, str):
        return content
    for encoding in ("utf-8-sig", "latin-1", "cp1252"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ImportParseError("Encodage du fichier MT940 non reconnu")


def _parse_yyymmdd(raw: str, entry_mmdd: str | None = None) -> str:
    if len(raw) != 6 or not raw.isdigit():
        raise ImportParseError(f"Date MT940 invalide : {raw}")
    year = int(raw[0:2])
    year += 2000 if year < 70 else 1900
    month = raw[2:4]
    day = raw[4:6]
    if entry_mmdd and len(entry_mmdd) == 4 and entry_mmdd.isdigit():
        month = entry_mmdd[0:2]
        day = entry_mmdd[2:4]
    return f"{year:04d}-{month}-{day}"


def _parse_amount(raw: str) -> Decimal:
    normalized = raw.replace(",", ".")
    try:
        return abs(Decimal(normalized))
    except InvalidOperation as exc:
        raise ImportParseError(f"Montant MT940 invalide : {raw}") from exc


def _split_field_61(content: str) -> tuple[str, str, str, str, str, str]:
    match = _FIELD_61_RE.match(content.strip())
    if not match:
        raise ImportParseError(f"Ligne :61: invalide : {content[:80]}")

    rest = match.group("rest")
    customer_ref = ""
    bank_ref = ""
    if "//" in rest:
        before, bank_ref = rest.split("//", 1)
        customer_ref = before[4:].strip() if len(before) > 4 else before.strip()
    else:
        customer_ref = rest[4:].strip() if len(rest) > 4 else rest.strip()

    return (
        match.group("value_date"),
        match.group("entry_date") or "",
        match.group("dc"),
        match.group("amount"),
        customer_ref.strip(),
        bank_ref.strip(),
    )


def _reference(stmt_ref: str, customer_ref: str, bank_ref: str, raw_line: str) -> str:
    parts = [p for p in (stmt_ref, customer_ref, bank_ref) if p]
    if parts:
        return "MT940-" + "/".join(parts)
    digest = hashlib.sha256(raw_line.encode("utf-8")).hexdigest()[:16]
    return f"MT940-{digest}"


def _parse_tags(lines: list[str]) -> tuple[str, list[tuple[str, str, int]]]:
    stmt_ref = ""
    transactions: list[tuple[str, str, int]] = []
    current_tag: str | None = None
    current_value: list[str] = []
    current_line = 0

    def flush_61() -> None:
        nonlocal current_tag, current_value, current_line
        if current_tag == "61":
            transactions.append((" ".join(current_value).strip(), "", current_line))

    def flush_86() -> None:
        if current_tag == "86" and transactions:
            field_61, _, idx = transactions[-1]
            transactions[-1] = (field_61, " ".join(current_value).strip(), idx)

    for line_no, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        match = _TAG_LINE_RE.match(line)
        if match:
            flush_86()
            flush_61()

            current_tag = match.group(1)
            current_value = [match.group(2)]
            if current_tag == "20":
                stmt_ref = match.group(2).strip()
            if current_tag == "61":
                current_line = line_no
        elif current_tag:
            current_value.append(line.strip())

    flush_86()
    flush_61()
    return stmt_ref, transactions


def parse_mt940(content: Union[str, bytes]) -> list[ParsedTransactionRow]:
    """Parse un relevé MT940 SWIFT."""
    text = _decode(content)
    if not text.strip():
        raise ImportParseError("Fichier MT940 vide")

    if ":61:" not in text:
        raise ImportParseError("Format MT940 invalide : aucune ligne :61: trouvée")

    stmt_ref, transactions = _parse_tags(text.splitlines())
    if not transactions:
        raise ImportParseError("Aucune transaction trouvée dans le fichier MT940")

    rows: list[ParsedTransactionRow] = []
    for field_61, libelle, line_no in transactions:
        value_date, entry_date, dc, amount_raw, customer_ref, bank_ref = _split_field_61(field_61)
        date_operation = _parse_yyymmdd(value_date, entry_date or None)
        date_valeur = _parse_yyymmdd(value_date) if entry_date else date_operation

        rows.append(
            ParsedTransactionRow(
                date_operation=date_operation,
                date_valeur=date_valeur,
                libelle=(libelle or customer_ref or bank_ref or "(sans libellé)")[:500],
                montant=_parse_amount(amount_raw),
                sens="DEBIT" if dc == "D" else "CREDIT",
                reference_banque=_reference(stmt_ref, customer_ref, bank_ref, field_61),
                source_line=line_no,
            )
        )

    return rows
