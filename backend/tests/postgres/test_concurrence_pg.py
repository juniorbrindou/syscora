"""Concurrence réelle (threads, sessions distinctes) : nécessite PostgreSQL.

    TEST_PG_URL=postgresql+psycopg://user:pass@127.0.0.1:5441/test pytest tests/postgres
"""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import models
from auth import ALGORITHM, SECRET_KEY, hash_password
from database import Base, get_db
from main import app
from seeders.orchestrator import seed_all
from tests.integration.conftest import Compta

PG_URL = os.getenv("TEST_PG_URL")
pytestmark = pytest.mark.skipif(not PG_URL, reason="TEST_PG_URL non défini (PostgreSQL requis)")


@pytest.fixture()
def pg_compta(client):
    engine = create_engine(PG_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    setup = Session()
    seed_all(setup)
    admin = models.User(email="pg_admin@yopmail.com", full_name="Admin PG", hashed_password=hash_password("Admin@2024"),
                        role=models.RoleEnum.ADMIN, is_active=True, is_email_verified=True)
    setup.add(admin)
    setup.commit()

    def get_db_pg():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = get_db_pg
    token = jwt.encode({"sub": str(admin.id), "exp": datetime.now(timezone.utc) + timedelta(minutes=30), "type": "access"},
                       SECRET_KEY, algorithm=ALGORITHM)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.put("/api/pcg/plan", headers=headers, json={"plan": "SYSCOHADA"}).status_code == 200
    yield Compta(client, headers, setup)
    setup.close()
    engine.dispose()


def test_reglements_simultanes_ne_depassent_pas_le_restant_du(pg_compta):
    c = pg_compta
    f = c.facture(c.tiers(), date="2026-03-10")           # 118 000 TTC, émise
    banque = c.banque()
    total = float(f["total_ttc"])

    with ThreadPoolExecutor(max_workers=6) as pool:
        codes = list(pool.map(lambda _: c.payer(f["id"], banque, total).status_code, range(6)))

    assert codes.count(201) == 1, codes
    c.db.expire_all()
    regles = c.db.query(models.Paiement).filter(models.Paiement.facture_id == f["id"]).all()
    assert len(regles) == 1 and float(regles[0].montant) == total
    assert c.statut(f["id"]) == "PAYEE"
    c.assert_balance_equilibree(2026)


def test_creations_simultanees_de_factures_numerotees_sans_collision(pg_compta):
    c = pg_compta
    tiers = c.tiers()
    with ThreadPoolExecutor(max_workers=6) as pool:
        factures = list(pool.map(lambda _: c.facture(tiers, date="2026-04-02", emettre=False)["numero"], range(6)))
    assert len(set(factures)) == 6, factures


def test_reglements_simultanes_de_factures_differentes_references_distinctes(pg_compta):
    c = pg_compta
    banque = c.banque()
    ids = [(f["id"], float(f["total_ttc"])) for f in (c.facture(c.tiers(), date="2026-03-10") for _ in range(5))]
    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = list(pool.map(lambda x: c.payer(x[0], banque, x[1], date="2026-03-20").status_code, ids))
    assert codes == [201] * 5, codes
    c.db.expire_all()
    refs = [e.reference for e in c.db.query(models.EcritureGrandLivre).filter(models.EcritureGrandLivre.reference.like("GL-BNQ-20260320-%"))]
    assert len(refs) == len(set(refs)) == 5
