import hashlib
import re
from decimal import Decimal, InvalidOperation
from typing import Optional, Union
from xml.etree.ElementTree import Element, ParseError, tostring

import defusedxml.common
from defusedxml.ElementTree import fromstring as _safe_fromstring

from import_bancaire.service import ImportParseError, ParsedTransactionRow

_OFX_HEADER_RE = re.compile(r"^OFXHEADER:.*?(?=<\?xml|<OFX)", re.DOTALL | re.IGNORECASE)
_STMTTRN_BLOCK_RE = re.compile(r"<STMTTRN>(.*?)</STMTTRN>", re.DOTALL | re.IGNORECASE)
_TAG_RE = re.compile(r"<([A-Z0-9]+)>([^<\r\n]+)", re.IGNORECASE)


def _decode(content: Union[str, bytes]) -> str:
    if isinstance(content, str):
        return content
    for encoding in ("utf-8-sig", "latin-1", "cp1252"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ImportParseError("Encodage du fichier OFX non reconnu")


def _strip_ofx_header(content: str) -> str:
    content = content.lstrip("\ufeff")
    if content.upper().startswith("OFXHEADER:"):
        match = _OFX_HEADER_RE.search(content)
        if match:
            return content[match.end() :]
        idx = content.find("<")
        if idx >= 0:
            return content[idx:]
    return content


def _parse_ofx_date(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    digits = re.sub(r"[^0-9]", "", raw)[:8]
    if len(digits) < 8:
        return None
    return f"{digits[0:4]}-{digits[4:6]}-{digits[6:8]}"


def _amount_and_sens(trnamt: str) -> tuple[Decimal, str]:
    try:
        value = Decimal(trnamt.replace(",", ".").strip())
    except InvalidOperation as exc:
        raise ImportParseError(f"Montant OFX invalide : {trnamt}") from exc
    return abs(value), "DEBIT" if value < 0 else "CREDIT"


def _build_libelle(name: str, memo: str) -> str:
    parts = [p.strip() for p in (name, memo) if p and p.strip()]
    return " — ".join(parts) if parts else "(sans libellé)"


def _reference(fitid: str, checknum: str, fallback: str) -> str:
    ref = fitid.strip() or checknum.strip()
    if ref:
        return f"OFX-{ref}"
    digest = hashlib.sha256(fallback.encode("utf-8")).hexdigest()[:16]
    return f"OFX-{digest}"


def _row_from_tags(tags: dict[str, str], block: str, index: int) -> ParsedTransactionRow:
    trnamt = tags.get("TRNAMT", "").strip()
    if not trnamt:
        raise ImportParseError(f"Transaction OFX {index} : TRNAMT manquant")

    date_operation = _parse_ofx_date(tags.get("DTPOSTED") or tags.get("DTUSER"))
    if not date_operation:
        raise ImportParseError(f"Transaction OFX {index} : date manquante")

    montant, sens = _amount_and_sens(trnamt)
    return ParsedTransactionRow(
        date_operation=date_operation,
        date_valeur=_parse_ofx_date(tags.get("DTAVAIL")),
        libelle=_build_libelle(tags.get("NAME", ""), tags.get("MEMO", ""))[:500],
        montant=montant,
        sens=sens,
        reference_banque=_reference(tags.get("FITID", ""), tags.get("CHECKNUM", ""), block),
        source_line=index,
    )


def _parse_tags_from_block(block: str) -> dict[str, str]:
    return {match.group(1).upper(): match.group(2).strip() for match in _TAG_RE.finditer(block)}


def _parse_ofx_sgml(content: str) -> list[ParsedTransactionRow]:
    blocks = _STMTTRN_BLOCK_RE.findall(content)
    if not blocks:
        blocks = re.split(r"<STMTTRN\s*>", content, flags=re.IGNORECASE)[1:]
        if not blocks:
            raise ImportParseError("Aucune transaction STMTTRN trouvée dans le fichier OFX")

    rows: list[ParsedTransactionRow] = []
    for index, block in enumerate(blocks, start=1):
        tags = _parse_tags_from_block(block)
        rows.append(_row_from_tags(tags, block, index))
    return rows


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1].upper()


def _find_text(parent: Element, name: str) -> str:
    for child in parent.iter():
        if _local_name(child.tag) == name and child.text:
            return child.text.strip()
    return ""


def _parse_ofx_xml(content: str) -> list[ParsedTransactionRow]:
    root = _safe_fromstring(content)
    stmt_nodes = [node for node in root.iter() if _local_name(node.tag) == "STMTTRN"]
    if not stmt_nodes:
        return []

    rows: list[ParsedTransactionRow] = []
    for index, node in enumerate(stmt_nodes, start=1):
        tags = {
            "TRNAMT": _find_text(node, "TRNAMT"),
            "DTPOSTED": _find_text(node, "DTPOSTED"),
            "DTUSER": _find_text(node, "DTUSER"),
            "DTAVAIL": _find_text(node, "DTAVAIL"),
            "FITID": _find_text(node, "FITID"),
            "CHECKNUM": _find_text(node, "CHECKNUM"),
            "NAME": _find_text(node, "NAME"),
            "MEMO": _find_text(node, "MEMO"),
        }
        block = tostring(node, encoding="unicode")
        rows.append(_row_from_tags(tags, block, index))
    return rows


def parse_ofx(content: Union[str, bytes]) -> list[ParsedTransactionRow]:
    """Parse un relevé OFX (SGML 1.x ou XML 2.x)."""
    text = _strip_ofx_header(_decode(content))
    if not text.strip():
        raise ImportParseError("Fichier OFX vide")

    if not re.search(r"<OFX\b|<STMTTRN\b", text, re.IGNORECASE):
        raise ImportParseError("Format OFX invalide : balises attendues introuvables")

    is_xml = bool(re.match(r"\s*<\?xml", text, re.IGNORECASE))

    try:
        rows = _parse_ofx_xml(text)
        if rows:
            return rows
    except defusedxml.common.DefusedXmlException as exc:
        raise ImportParseError("Fichier OFX XML rejeté : contenu XML non autorisé") from exc
    except ParseError:
        if is_xml:
            raise ImportParseError("Fichier OFX XML invalide")

    return _parse_ofx_sgml(text)
