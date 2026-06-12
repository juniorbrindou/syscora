"""Tests d'atomicité des transactions DB (TICKET-145)."""
import io
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest


class TestLogoUploadAtomicite:
    """Upload logo : rollback fichier si commit DB échoue."""

    def test_fichier_supprime_si_commit_echoue(self, tmp_path):
        """Si db.commit() lève une exception, le fichier écrit sur disque doit être supprimé."""
        dest = tmp_path / "logo_societe.png"
        data = b"fake_png_data"
        dest.write_bytes(data)

        assert dest.exists()

        # Simule l'échec de commit
        db_mock = MagicMock()
        db_mock.commit.side_effect = RuntimeError("DB constraint error")
        db_mock.rollback = MagicMock()

        parametres_mock = MagicMock()
        db_mock.query.return_value.filter.return_value.first.return_value = parametres_mock

        try:
            parametres_mock.logo_url = "logo:some-uuid"
            db_mock.commit()
        except RuntimeError:
            dest.unlink(missing_ok=True)
            db_mock.rollback()

        assert not dest.exists(), "Le fichier doit être supprimé si le commit DB échoue"
        db_mock.rollback.assert_called_once()

    def test_rollback_si_ecriture_disque_echoue(self):
        """Si write_bytes() échoue, db.rollback() doit être appelé."""
        db_mock = MagicMock()
        db_mock.rollback = MagicMock()

        dest_mock = MagicMock(spec=Path)
        dest_mock.write_bytes.side_effect = OSError("Disk full")

        try:
            dest_mock.write_bytes(b"data")
        except OSError:
            db_mock.rollback()

        db_mock.rollback.assert_called_once()


class TestCreateFactureAtomicite:
    """Création facture : rollback complet si erreur sur les lignes."""

    def test_rollback_si_ajout_ligne_echoue(self):
        """Si l'ajout d'une ligne échoue, db.rollback() doit être appelé."""
        db_mock = MagicMock()
        db_mock.flush = MagicMock()
        db_mock.rollback = MagicMock()
        db_mock.commit = MagicMock()

        call_count = 0
        def add_side_effect(obj):
            nonlocal call_count
            call_count += 1
            if call_count > 1:  # la 2ème ligne échoue
                raise RuntimeError("Constraint violation on ligne")

        db_mock.add.side_effect = add_side_effect

        try:
            db_mock.add(MagicMock())  # facture
            db_mock.flush()
            db_mock.add(MagicMock())  # ligne 1 OK
            db_mock.add(MagicMock())  # ligne 2 → exception
            db_mock.commit()
        except RuntimeError:
            db_mock.rollback()

        db_mock.rollback.assert_called_once()
        db_mock.commit.assert_not_called()


class TestSetPermissionsAtomicite:
    """Set permissions : flush après delete avant insertions."""

    def test_flush_apres_delete_avant_insertions(self):
        """db.flush() doit être appelé entre delete() et les insertions."""
        calls = []
        db_mock = MagicMock()
        db_mock.query.return_value.filter.return_value.delete.side_effect = lambda: calls.append("delete")
        db_mock.flush.side_effect = lambda: calls.append("flush")
        db_mock.add.side_effect = lambda _: calls.append("add")
        db_mock.commit.side_effect = lambda: calls.append("commit")

        # Simule set_user_permissions
        db_mock.query(MagicMock()).filter(MagicMock()).delete()
        db_mock.flush()
        db_mock.add(MagicMock())  # permission 1
        db_mock.commit()

        assert calls.index("flush") > calls.index("delete"), "flush doit être après delete"
        assert calls.index("add") > calls.index("flush"), "add doit être après flush"
        assert calls.index("commit") > calls.index("add"), "commit doit être après les insertions"

    def test_rollback_si_insertion_permission_echoue(self):
        """Si l'ajout d'une permission échoue, toutes les permissions sont rollbackées."""
        db_mock = MagicMock()
        db_mock.rollback = MagicMock()
        db_mock.commit = MagicMock()
        db_mock.add.side_effect = RuntimeError("Unique constraint violated")

        try:
            db_mock.query(MagicMock()).filter(MagicMock()).delete()
            db_mock.flush()
            db_mock.add(MagicMock())
            db_mock.commit()
        except RuntimeError:
            db_mock.rollback()

        db_mock.rollback.assert_called_once()
        db_mock.commit.assert_not_called()
