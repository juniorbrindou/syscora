"""Tests Grand Livre — double-entry bookkeeping."""
import pytest


class TestJournaux:
    def test_list_journaux(self, client, auth_headers, sample_journal):
        resp = client.get("/api/journaux", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) >= 1

    def test_create_journal(self, client, auth_headers):
        resp = client.post("/api/journaux", headers=auth_headers, json={
            "code": "BNQ2",
            "libelle": "Banque secondaire",
            "type": "BANQUE",
        })
        assert resp.status_code == 201


class TestEcrituresGL:
    def _payload(self, journal_id, compte_id_1, compte_id_2):
        return {
            "date_ecriture": "2026-01-31T00:00:00Z",
            "libelle": "Test écriture GL",
            "journal_id": journal_id,
            "lignes": [
                {"compte_id": compte_id_1, "debit": 1000.00, "credit": 0},
                {"compte_id": compte_id_2, "debit": 0, "credit": 1000.00},
            ],
        }

    def test_create_ecriture_equilibree(self, client, auth_headers, sample_journal, sample_compte_general, sample_classe, db):
        from models import CompteGeneral, TypeCompteGeneral
        compte2 = CompteGeneral(
            numero="512000",
            libelle="Banque",
            type=TypeCompteGeneral.ACTIF,
            classe_id=sample_classe.id,
        )
        db.add(compte2)
        db.commit()
        db.refresh(compte2)

        payload = self._payload(sample_journal.id, sample_compte_general.id, compte2.id)
        resp = client.post("/api/grand-livre", headers=auth_headers, json=payload)
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["reference"].startswith("GL-")
        assert len(data["lignes"]) == 2

    def test_create_ecriture_non_equilibree(self, client, auth_headers, sample_journal, sample_compte_general, sample_classe, db):
        from models import CompteGeneral, TypeCompteGeneral
        compte2 = CompteGeneral(
            numero="512001",
            libelle="Banque 2",
            type=TypeCompteGeneral.ACTIF,
            classe_id=sample_classe.id,
        )
        db.add(compte2)
        db.commit()

        payload = {
            "date_ecriture": "2026-01-31T00:00:00Z",
            "libelle": "Écriture déséquilibrée",
            "journal_id": sample_journal.id,
            "lignes": [
                {"compte_id": sample_compte_general.id, "debit": 1000.00, "credit": 0},
                {"compte_id": compte2.id, "debit": 0, "credit": 500.00},
            ],
        }
        resp = client.post("/api/grand-livre", headers=auth_headers, json=payload)
        assert resp.status_code == 422

    def test_create_ecriture_une_seule_ligne(self, client, auth_headers, sample_journal, sample_compte_general):
        payload = {
            "date_ecriture": "2026-01-31T00:00:00Z",
            "libelle": "Une seule ligne",
            "journal_id": sample_journal.id,
            "lignes": [
                {"compte_id": sample_compte_general.id, "debit": 1000.00, "credit": 0},
            ],
        }
        resp = client.post("/api/grand-livre", headers=auth_headers, json=payload)
        assert resp.status_code == 422

    def test_list_ecritures_gl(self, client, auth_headers):
        resp = client.get("/api/grand-livre", headers=auth_headers)
        assert resp.status_code == 200
        assert "data" in resp.json()
        assert "meta" in resp.json()

    def test_create_ecriture_refuse_compte_autre_plan(
        self, client, auth_headers, sample_journal, sample_classe, db
    ):
        from models import CompteGeneral, TypeCompteGeneral, GlobalSetting
        db.add(GlobalSetting(key="plan_comptable", value="PCG"))
        compte_pcg = CompteGeneral(
            numero="607200",
            libelle="Charge PCG",
            type=TypeCompteGeneral.CHARGE,
            classe_id=sample_classe.id,
            chart_of_accounts="PCG",
        )
        compte_sys = CompteGeneral(
            numero="621",
            libelle="Charge SYS",
            type=TypeCompteGeneral.CHARGE,
            classe_id=sample_classe.id,
            chart_of_accounts="SYSCOHADA",
        )
        db.add_all([compte_pcg, compte_sys])
        db.commit()
        payload = {
            "date_ecriture": "2026-01-31T00:00:00Z",
            "libelle": "Mix plans",
            "journal_id": sample_journal.id,
            "lignes": [
                {"compte_id": compte_pcg.id, "debit": 100.0, "credit": 0},
                {"compte_id": compte_sys.id, "debit": 0, "credit": 100.0},
            ],
        }
        resp = client.post("/api/grand-livre", headers=auth_headers, json=payload)
        assert resp.status_code == 422
