"""Service d'export Excel / CSV générique — TICKET-125."""
import csv
import io
import logging
from datetime import date
from enum import Enum
from typing import Any, Optional

from fastapi import HTTPException, status
from fastapi.responses import Response, StreamingResponse

_logger = logging.getLogger("syscora.export")

EXPORT_MAX_ROWS = 10_000
EXPORT_WARN_ROWS = 5_000


def check_export_limit(rows: list) -> None:
    """Lève 413 si le nombre de lignes dépasse la limite d'export."""
    count = len(rows)
    if count >= EXPORT_WARN_ROWS:
        _logger.warning("Export volumineux : %d lignes — limite absolue %d", count, EXPORT_MAX_ROWS)
    if count > EXPORT_MAX_ROWS:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"L'export dépasse la limite de {EXPORT_MAX_ROWS} lignes ({count} lignes demandées). "
                "Affinez vos filtres ou contactez votre administrateur."
            ),
        )


class ExportFormat(str, Enum):
    XLSX = "xlsx"
    CSV = "csv"


def export_to_xlsx(
    titre: str,
    colonnes: list[str],
    lignes: list[list[Any]],
    totaux: Optional[list[Any]] = None,
) -> io.BytesIO:
    """Construit un workbook openpyxl et retourne un BytesIO."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = titre[:31]  # Excel : max 31 chars

    header_fill = PatternFill("solid", fgColor="1F497D")
    total_fill = PatternFill("solid", fgColor="D9E1F2")

    # En-têtes
    for col_idx, nom in enumerate(colonnes, 1):
        cell = ws.cell(row=1, column=col_idx, value=nom)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Données
    for row_idx, ligne in enumerate(lignes, 2):
        for col_idx, val in enumerate(ligne, 1):
            ws.cell(row=row_idx, column=col_idx, value=val)

    # Ligne de totaux
    if totaux:
        total_row = len(lignes) + 2
        for col_idx, val in enumerate(totaux, 1):
            cell = ws.cell(row=total_row, column=col_idx, value=val)
            cell.font = Font(bold=True)
            cell.fill = total_fill

    # Largeur colonnes auto
    max_rows_sample = min(len(lignes) + 1, 50)
    for col_idx, nom in enumerate(colonnes, 1):
        col_letter = get_column_letter(col_idx)
        max_len = len(nom)
        for row_idx in range(2, max_rows_sample + 2):
            cell_val = ws.cell(row=row_idx, column=col_idx).value
            if cell_val is not None:
                max_len = max(max_len, len(str(cell_val)))
        ws.column_dimensions[col_letter].width = min(max_len + 2, 50)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def export_to_csv(colonnes: list[str], lignes: list[list[Any]]) -> str:
    """Retourne le CSV en string UTF-8 avec BOM (compatibilité Excel Windows)."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_NONNUMERIC)
    writer.writerow(colonnes)
    for ligne in lignes:
        writer.writerow(ligne)
    return "﻿" + output.getvalue()


def _today_str() -> str:
    return date.today().isoformat()


def make_xlsx_response(buf: io.BytesIO, filename: str) -> StreamingResponse:
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers,
    )


def make_csv_response(content: str, filename: str) -> Response:
    return Response(
        content=content.encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8-sig",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Helpers de conversion ─────────────────────────────────────────────────────

def pnl_to_rows(lignes_pnl) -> tuple[list[str], list[list]]:
    cols = ["Axe", "Compte", "Libellé compte", "Type", "Débit", "Crédit", "Charges", "Produits", "Solde"]
    rows = []
    for l in lignes_pnl:
        rows.append([
            l.axe_code or "",
            l.compte_code,
            l.compte_nom,
            l.compte_type,
            float(l.total_debit),
            float(l.total_credit),
            float(l.charges),
            float(l.produits),
            float(l.solde),
        ])
    return cols, rows


def balance_to_rows(lignes_balance) -> tuple[list[str], list[list]]:
    cols = ["Axe", "Compte", "Libellé compte", "Type", "Débit cumulé", "Crédit cumulé", "Solde net", "Nb écritures"]
    rows = []
    for l in lignes_balance:
        rows.append([
            l.axe_code or "",
            l.compte_code,
            l.compte_nom,
            l.compte_type,
            float(l.solde_debit_cumul),
            float(l.solde_credit_cumul),
            float(l.solde_net),
            l.nb_ecritures,
        ])
    return cols, rows


def budget_reel_to_rows(periodes) -> tuple[list[str], list[list]]:
    cols = ["Période", "Prévu", "Réalisé", "Écart", "Taux réalisation (%)"]
    rows = []
    for p in periodes:
        rows.append([
            p.label,
            float(p.prevu) if p.prevu is not None else "",
            float(p.realise),
            float(p.ecart) if p.ecart is not None else "",
            p.taux_realisation if p.taux_realisation is not None else "",
        ])
    return cols, rows
