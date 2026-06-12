"""Tests Epic 7 — pièces jointes : upload sécurisé, path traversal, atomicité (TICKET-163)."""
import io
from datetime import datetime

import pytest

import models
import piece_jointe_service

PDF_BYTES = b"%PDF-1.4 contenu de test"


@pytest.fixture()
def storage_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(piece_jointe_service, "get_storage_dir", lambda slug: tmp_path)
    return tmp_path


@pytest.fixture()
def sample_facture(db, sample_tiers, admin_user):
    facture = models.Facture(
        numero="F-VTE-2026-9001",
        type="VENTE",
        statut="EMISE",
        tiers_id=sample_tiers.id,
        date_facture=datetime(2026, 6, 1),
        total_ht=100, total_tva=20, total_ttc=120,
        user_id=admin_user.id,
    )
    db.add(facture)
    db.commit()
    db.refresh(facture)
    return facture


def _upload(client, headers, facture_id, filename, content, mime="application/pdf"):
    return client.post(
        f"/api/pieces-jointes/FACTURE/{facture_id}",
        headers=headers,
        files={"file": (filename, io.BytesIO(content), mime)},
    )


class TestUpload:
    def test_upload_pdf_ok(self, client, auth_headers, storage_dir, sample_facture):
        resp = _upload(client, auth_headers, sample_facture.id, "justificatif.pdf", PDF_BYTES)
        assert resp.status_code == 201, resp.text
        data = resp.json()["data"]
        assert data["nom_fichier"] == "justificatif.pdf"
        assert data["mime_type"] == "application/pdf"
        assert data["entite_type"] == "FACTURE"

    def test_extension_interdite(self, client, auth_headers, storage_dir, sample_facture):
        resp = _upload(client, auth_headers, sample_facture.id, "script.exe", b"MZ\x90\x00")
        assert resp.status_code == 422

    def test_fichier_trop_volumineux(self, client, auth_headers, storage_dir, sample_facture, monkeypatch):
        monkeypatch.setattr(piece_jointe_service, "MAX_SIZE_OCTETS", 10)
        resp = _upload(client, auth_headers, sample_facture.id, "gros.pdf", b"%PDF" + b"x" * 100)
        assert resp.status_code == 413

    def test_parent_inexistant(self, client, auth_headers, storage_dir):
        resp = _upload(client, auth_headers, 99999, "doc.pdf", PDF_BYTES)
        assert resp.status_code == 404

    def test_mime_spoofe_refuse(self, client, auth_headers, storage_dir, sample_facture):
        # un exécutable renommé en .pdf — les magic bytes ne correspondent pas
        resp = _upload(client, auth_headers, sample_facture.id, "fake.pdf", b"MZ\x90\x00\x03exe")
        assert resp.status_code == 422

    def test_path_traversal_neutralise(self, client, auth_headers, storage_dir, sample_facture):
        resp = _upload(client, auth_headers, sample_facture.id, "../../evil.pdf", PDF_BYTES)
        assert resp.status_code == 201
        data = resp.json()["data"]
        # le nom affiché est assaini et le stockage est un UUID dans le répertoire dédié
        assert "/" not in data["nom_fichier"] and ".." not in data["nom_fichier"]
        fichiers = list(storage_dir.iterdir())
        assert len(fichiers) == 1
        assert fichiers[0].name != "evil.pdf"
        assert len(fichiers[0].stem) == 32  # uuid4().hex


class TestDownloadDelete:
    def _uploaded(self, client, auth_headers, sample_facture) -> int:
        resp = _upload(client, auth_headers, sample_facture.id, "doc.pdf", PDF_BYTES)
        return resp.json()["data"]["id"]

    def test_liste(self, client, auth_headers, storage_dir, sample_facture):
        self._uploaded(client, auth_headers, sample_facture)
        resp = client.get(f"/api/pieces-jointes/FACTURE/{sample_facture.id}", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 1

    def test_download_avec_nom_original(self, client, auth_headers, storage_dir, sample_facture):
        pj_id = self._uploaded(client, auth_headers, sample_facture)
        resp = client.get(f"/api/pieces-jointes/{pj_id}/download", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.content == PDF_BYTES
        assert "attachment" in resp.headers["content-disposition"]
        assert "doc.pdf" in resp.headers["content-disposition"]

    def test_delete_supprime_fichier_et_ligne(self, client, auth_headers, db, storage_dir, sample_facture):
        pj_id = self._uploaded(client, auth_headers, sample_facture)
        assert len(list(storage_dir.iterdir())) == 1

        resp = client.delete(f"/api/pieces-jointes/{pj_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert list(storage_dir.iterdir()) == []
        assert db.query(models.PieceJointe).filter(models.PieceJointe.id == pj_id).first() is None


class TestAtomicite:
    def test_echec_commit_supprime_fichier(self, db, storage_dir, sample_facture, admin_user, monkeypatch):
        def _boom():
            raise RuntimeError("panne DB simulée")

        monkeypatch.setattr(db, "commit", _boom)
        with pytest.raises(RuntimeError):
            piece_jointe_service.sauvegarder(
                db,
                tenant_slug=None,
                entite_type=models.EntitePieceJointe.FACTURE,
                entite_id=sample_facture.id,
                nom_fichier="doc.pdf",
                data=PDF_BYTES,
                user_id=admin_user.id,
            )
        assert list(storage_dir.iterdir()) == []
