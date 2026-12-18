"""Le générateur de jeu de données : volumes, équilibre du grand livre, garde-fous."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent


def _lancer(args, env_extra):
    env = {**os.environ, "ADMIN_INITIAL_PASSWORD": "x", **env_extra}
    return subprocess.run([sys.executable, *args], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=240)


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    d = tmp_path_factory.mktemp("jeu")
    env = {"DATABASE_URL": f"sqlite:///{d / 'demo.db'}", "TENANTS_FILES_ROOT": str(d / "fichiers")}
    prep = _lancer(["-c", "import models; from database import _fallback_engine as e; models.Base.metadata.create_all(e);"
                          "from sqlalchemy.orm import sessionmaker; from seeders.orchestrator import seed_all;"
                          "import main; db=sessionmaker(bind=e)(); seed_all(db)"], env)
    assert prep.returncode == 0, prep.stderr[-800:]
    run = _lancer(["scripts/generer_jeu_donnees.py", "--base-jetable"], env)
    assert run.returncode == 0, run.stderr[-800:] + run.stdout[-400:]
    return d, env, run.stdout


def test_300_lignes_par_table_metier(base):
    d, _, sortie = base
    c = sqlite3.connect(d / "demo.db")
    for table in ("tiers", "articles", "factures", "lignes_facture", "paiements", "avoirs", "devis", "relances_clients",
                  "factures_recurrentes", "ecritures_grand_livre", "lignes_ecriture", "transactions_bancaires",
                  "rapprochements_bancaires", "ecritures_analytiques", "regles_repartition", "executions_repartition",
                  "budgets", "lignes_budget", "pieces_jointes"):
        assert c.execute(f"select count(*) from {table}").fetchone()[0] >= 300, table
    assert len(list((d / "fichiers" / "default" / "uploads" / "pieces_jointes").iterdir())) >= 300


def test_grand_livre_equilibre_et_coherent_avec_les_documents(base):
    d, _, _ = base
    c = sqlite3.connect(d / "demo.db")
    assert c.execute("select count(*) from (select ecriture_id from lignes_ecriture group by ecriture_id "
                     "having round(sum(debit)-sum(credit),2)!=0)").fetchone()[0] == 0
    solde_411 = c.execute("select round(sum(debit-credit),2) from lignes_ecriture l join comptes_generaux g on g.id=l.compte_id "
                          "where g.numero='411' and g.chart_of_accounts='SYSCOHADA'").fetchone()[0]
    documents = c.execute("""select round((select sum(total_ttc) from factures where type='VENTE' and statut in ('EMISE','PAYEE'))
        -(select sum(p.montant) from paiements p join factures f on f.id=p.facture_id where f.type='VENTE')
        -(select sum(montant_ttc) from avoirs where statut='EMIS'),2)""").fetchone()[0]
    assert solde_411 == documents


def test_refuse_une_base_deja_remplie(base):
    _, env, _ = base
    r = _lancer(["scripts/generer_jeu_donnees.py", "--base-jetable"], env)
    assert r.returncode != 0 and "déjà des factures" in (r.stdout + r.stderr)


def test_refuse_sans_confirmation_ni_hote_distant(base):
    _, env, _ = base
    assert _lancer(["scripts/generer_jeu_donnees.py"], env).returncode != 0
    distant = {**env, "DATABASE_URL": "postgresql+psycopg://u:p@prod.exemple.com:5432/syscora"}
    r = _lancer(["scripts/generer_jeu_donnees.py", "--base-jetable"], distant)
    assert r.returncode != 0
