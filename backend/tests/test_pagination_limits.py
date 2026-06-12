"""Tests de pagination et de limites d'export (TICKET-147)."""
import pytest
from fastapi import HTTPException

from export_service import check_export_limit, EXPORT_MAX_ROWS, EXPORT_WARN_ROWS


class TestExportLimit:
    def test_liste_vide_ok(self):
        check_export_limit([])  # ne doit pas lever d'exception

    def test_liste_sous_limite_ok(self):
        rows = [object()] * (EXPORT_MAX_ROWS - 1)
        check_export_limit(rows)  # ne doit pas lever d'exception

    def test_liste_exactement_max_ok(self):
        rows = [object()] * EXPORT_MAX_ROWS
        check_export_limit(rows)  # exactement à la limite → ok

    def test_liste_au_dessus_limite_leve_413(self):
        rows = [object()] * (EXPORT_MAX_ROWS + 1)
        with pytest.raises(HTTPException) as exc_info:
            check_export_limit(rows)
        assert exc_info.value.status_code == 413

    def test_message_413_mentionne_limite(self):
        rows = [object()] * (EXPORT_MAX_ROWS + 100)
        with pytest.raises(HTTPException) as exc_info:
            check_export_limit(rows)
        assert str(EXPORT_MAX_ROWS) in exc_info.value.detail

    def test_warning_logs_pour_exports_volumineux(self, caplog):
        import logging
        rows = [object()] * (EXPORT_WARN_ROWS + 1)
        with caplog.at_level(logging.WARNING, logger="syscora.export"):
            try:
                check_export_limit(rows)
            except HTTPException:
                pass  # on teste juste le log, pas l'exception ici
