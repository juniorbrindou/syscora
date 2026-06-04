"""Tests du lettrage comptable."""
import pytest
from decimal import Decimal


@pytest.fixture()
def deux_lignes_opposees(db, sample_compte_general, sample_journal, admin_user):
    """Crée deux lignes GL équilibrées sur le même compte (débit + crédit = 0)."""
    from models import EcritureGrandLivre, LigneEcriture
    from datetime import datetime, timezone

    e1 = EcritureGrandLivre(
        reference="GL-OD-20260101-0001",
        date_ecriture=datetime(2026, 1, 1, tzinfo=timezone.utc),
        libelle="Facture client",
        journal_id=sample_journal.id,
        user_id=admin_user.id,
    )
    db.add(e1)
    db.flush()
    lg1 = LigneEcriture(ecriture_id=e1.id, compte_id=sample_compte_general.id, debit=Decimal("1000"), credit=Decimal("0"))
    db.add(lg1)

    e2 = EcritureGrandLivre(
        reference="GL-BNQ-20260115-0001",
        date_ecriture=datetime(2026, 1, 15, tzinfo=timezone.utc),
        libelle="Règlement client",
        journal_id=sample_journal.id,
        user_id=admin_user.id,
    )
    db.add(e2)
    db.flush()
    lg2 = LigneEcriture(ecriture_id=e2.id, compte_id=sample_compte_general.id, debit=Decimal("0"), credit=Decimal("1000"))
    db.add(lg2)

    db.commit()
    db.refresh(lg1)
    db.refresh(lg2)
    return lg1, lg2


class TestLettrage:
    def test_lister_non_lettrees(self, client, auth_headers, deux_lignes_opposees, sample_compte_general):
        resp = client.get(f"/api/comptes-generaux/{sample_compte_general.id}/non-lettrees", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["meta"]["total"] >= 2

    def test_lettrage_equilibre(self, client, auth_headers, deux_lignes_opposees, sample_compte_general):
        lg1, lg2 = deux_lignes_opposees
        resp = client.post("/api/lettrage", headers=auth_headers, json={
            "compte_id": sample_compte_general.id,
            "ligne_ids": [lg1.id, lg2.id],
        })
        assert resp.status_code == 201
        data = resp.json()["data"]
        assert data["lettre"] == "A"
        assert data["nb_lignes"] == 2
        assert Decimal(str(data["total_debit"])) == Decimal("1000")

    def test_lettrage_desequilibre(self, client, auth_headers, sample_compte_general, sample_journal, admin_user, db):
        from models import EcritureGrandLivre, LigneEcriture
        from datetime import datetime, timezone

        e = EcritureGrandLivre(
            reference="GL-OD-20260201-DESEQ",
            date_ecriture=datetime(2026, 2, 1, tzinfo=timezone.utc),
            libelle="Test déséquilibre",
            journal_id=sample_journal.id,
            user_id=admin_user.id,
        )
        db.add(e)
        db.flush()
        lg1 = LigneEcriture(ecriture_id=e.id, compte_id=sample_compte_general.id, debit=Decimal("500"), credit=Decimal("0"))
        lg2 = LigneEcriture(ecriture_id=e.id, compte_id=sample_compte_general.id, debit=Decimal("0"), credit=Decimal("300"))
        db.add_all([lg1, lg2])
        db.commit()
        db.refresh(lg1)
        db.refresh(lg2)

        resp = client.post("/api/lettrage", headers=auth_headers, json={
            "compte_id": sample_compte_general.id,
            "ligne_ids": [lg1.id, lg2.id],
        })
        assert resp.status_code == 400
        assert "équilibré" in resp.json()["message"].lower()

    def test_lettrage_une_seule_ligne(self, client, auth_headers, deux_lignes_opposees, sample_compte_general):
        lg1, _ = deux_lignes_opposees
        resp = client.post("/api/lettrage", headers=auth_headers, json={
            "compte_id": sample_compte_general.id,
            "ligne_ids": [lg1.id],
        })
        assert resp.status_code == 400

    def test_double_lettrage_interdit(self, client, auth_headers, deux_lignes_opposees, sample_compte_general):
        lg1, lg2 = deux_lignes_opposees
        client.post("/api/lettrage", headers=auth_headers, json={
            "compte_id": sample_compte_general.id,
            "ligne_ids": [lg1.id, lg2.id],
        })
        resp = client.post("/api/lettrage", headers=auth_headers, json={
            "compte_id": sample_compte_general.id,
            "ligne_ids": [lg1.id, lg2.id],
        })
        assert resp.status_code == 400
        assert "déjà lettrée" in resp.json()["message"].lower()

    def test_delettrage(self, client, auth_headers, deux_lignes_opposees, sample_compte_general):
        lg1, lg2 = deux_lignes_opposees
        client.post("/api/lettrage", headers=auth_headers, json={
            "compte_id": sample_compte_general.id,
            "ligne_ids": [lg1.id, lg2.id],
        })
        resp = client.delete(
            f"/api/lettrage?compte_id={sample_compte_general.id}&lettre=A",
            headers=auth_headers,
        )
        assert resp.status_code == 200

        # Vérifier que les lignes sont délettrées
        non_lettrees = client.get(
            f"/api/comptes-generaux/{sample_compte_general.id}/non-lettrees",
            headers=auth_headers,
        )
        assert non_lettrees.json()["meta"]["total"] >= 2

    def test_incrément_lettres(self, client, auth_headers, sample_compte_general, sample_journal, admin_user, db):
        from models import EcritureGrandLivre, LigneEcriture
        from datetime import datetime, timezone

        def make_pair(ref_suffix, montant):
            e1 = EcritureGrandLivre(
                reference=f"GL-OD-20260301-{ref_suffix}A",
                date_ecriture=datetime(2026, 3, 1, tzinfo=timezone.utc),
                libelle="Paire test",
                journal_id=sample_journal.id,
                user_id=admin_user.id,
            )
            e2 = EcritureGrandLivre(
                reference=f"GL-OD-20260301-{ref_suffix}B",
                date_ecriture=datetime(2026, 3, 1, tzinfo=timezone.utc),
                libelle="Paire test 2",
                journal_id=sample_journal.id,
                user_id=admin_user.id,
            )
            db.add_all([e1, e2])
            db.flush()
            lg1 = LigneEcriture(ecriture_id=e1.id, compte_id=sample_compte_general.id, debit=Decimal(str(montant)), credit=Decimal("0"))
            lg2 = LigneEcriture(ecriture_id=e2.id, compte_id=sample_compte_general.id, debit=Decimal("0"), credit=Decimal(str(montant)))
            db.add_all([lg1, lg2])
            db.commit()
            db.refresh(lg1)
            db.refresh(lg2)
            return lg1.id, lg2.id

        ids1 = make_pair("X1", 100)
        ids2 = make_pair("X2", 200)

        r1 = client.post("/api/lettrage", headers=auth_headers, json={"compte_id": sample_compte_general.id, "ligne_ids": list(ids1)})
        r2 = client.post("/api/lettrage", headers=auth_headers, json={"compte_id": sample_compte_general.id, "ligne_ids": list(ids2)})

        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["data"]["lettre"] != r2.json()["data"]["lettre"]
