"""Tests TICKET-125 — service d'export Excel / CSV."""
import io

from openpyxl import load_workbook

from export_service import (
    ExportFormat,
    export_to_csv,
    export_to_xlsx,
    make_csv_response,
    make_xlsx_response,
)

COLS = ["Code", "Libellé", "Montant"]
ROWS = [
    ["601000", "Achats matières", 1500.50],
    ["706000", "Prestations", 3200.00],
]


class TestExportXlsx:
    def test_structure_colonnes_et_lignes(self):
        buf = export_to_xlsx("Rapport test", COLS, ROWS)
        wb = load_workbook(buf)
        ws = wb.active

        assert ws.title == "Rapport test"
        assert [c.value for c in ws[1]] == COLS
        assert ws.max_row == 1 + len(ROWS)
        assert ws.cell(row=2, column=1).value == "601000"
        assert ws.cell(row=3, column=3).value == 3200.00

    def test_ligne_totaux(self):
        buf = export_to_xlsx("Avec totaux", COLS, ROWS, totaux=["TOTAL", "", 4700.50])
        ws = load_workbook(buf).active

        assert ws.max_row == 1 + len(ROWS) + 1
        total_row = ws.max_row
        assert ws.cell(row=total_row, column=1).value == "TOTAL"
        assert ws.cell(row=total_row, column=3).value == 4700.50
        assert ws.cell(row=total_row, column=1).font.bold

    def test_entete_en_gras(self):
        ws = load_workbook(export_to_xlsx("T", COLS, ROWS)).active
        assert all(c.font.bold for c in ws[1])

    def test_titre_tronque_31_chars(self):
        ws = load_workbook(export_to_xlsx("X" * 50, COLS, ROWS)).active
        assert len(ws.title) == 31

    def test_retourne_bytesio_pret_a_lire(self):
        buf = export_to_xlsx("T", COLS, [])
        assert isinstance(buf, io.BytesIO)
        assert buf.tell() == 0


class TestExportCsv:
    def test_bom_utf8(self):
        content = export_to_csv(COLS, ROWS)
        assert content.startswith("﻿")

    def test_separateur_point_virgule(self):
        content = export_to_csv(COLS, ROWS)
        premiere_ligne = content.lstrip("﻿").splitlines()[0]
        assert premiere_ligne == '"Code";"Libellé";"Montant"'

    def test_nb_lignes(self):
        content = export_to_csv(COLS, ROWS)
        assert len(content.lstrip("﻿").strip().splitlines()) == 1 + len(ROWS)

    def test_valeurs_numeriques_non_quotees(self):
        content = export_to_csv(COLS, ROWS)
        assert "1500.5" in content


class TestResponses:
    def test_xlsx_response_headers(self):
        resp = make_xlsx_response(export_to_xlsx("T", COLS, ROWS), "syscora-test.xlsx")
        assert resp.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert 'filename="syscora-test.xlsx"' in resp.headers["content-disposition"]

    def test_csv_response_headers(self):
        resp = make_csv_response(export_to_csv(COLS, ROWS), "syscora-test.csv")
        assert resp.media_type == "text/csv; charset=utf-8-sig"
        assert 'filename="syscora-test.csv"' in resp.headers["content-disposition"]


class TestExportFormat:
    def test_valeurs(self):
        assert ExportFormat.XLSX.value == "xlsx"
        assert ExportFormat.CSV.value == "csv"
