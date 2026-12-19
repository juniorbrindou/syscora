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


# ── Mode --ajouter : base déjà utilisée, exercice 2025 clos ─────────────────────────────────

PREPARATION_BASE_EXISTANTE = """
import models, main
from datetime import datetime, timezone
from decimal import Decimal
from database import _fallback_engine as e
from sqlalchemy.orm import sessionmaker
from seeders.orchestrator import seed_all
models.Base.metadata.create_all(e)
db = sessionmaker(bind=e)()
seed_all(db)
u = db.query(models.User).first()
cg = {c.numero: c for c in db.query(models.CompteGeneral).filter(models.CompteGeneral.chart_of_accounts == 'SYSCOHADA')}
db.add_all([
    models.ExerciceComptable(annee=2025, date_debut=datetime(2025,1,1,tzinfo=timezone.utc), date_fin=datetime(2025,12,31,tzinfo=timezone.utc), statut=models.ExerciceStatut.CLOS),
    models.ExerciceComptable(annee=2026, date_debut=datetime(2026,1,1,tzinfo=timezone.utc), date_fin=datetime(2026,12,31,tzinfo=timezone.utc), statut=models.ExerciceStatut.OUVERT),
    models.CompteBancaire(code='BNP-01', libelle='Banque réelle', compte_gl_id=cg['521'].id),
    models.AxeAnalytique(code='CC-REEL', libelle='Axe réel', type=models.TypeAxe.CENTRE_COUT),
])
t = models.Tiers(code='CLI-REEL', raison_sociale='Client réel', type=models.TypeTiers.CLIENT, code_pays='CI', compte_client_id=cg['411'].id)
db.add(t); db.flush()
tva = models.TauxTVA(taux=18.0, libelle='TVA 18'); db.add(tva); db.flush()
db.add(models.Facture(numero='F-VTE-2026-0001', type='VENTE', statut='EMISE', tiers_id=t.id, date_facture=datetime(2026,6,5,tzinfo=timezone.utc),
    total_ht=Decimal('171610.17'), total_tva=Decimal('30889.83'), total_ttc=Decimal('202500'), user_id=u.id))
for m in range(1, 6):
    db.add(models.PeriodeComptable(libelle=f'2026-{m:02d}', exercice=2026, mois_debut=m, mois_fin=m, is_closed=True))
db.commit()
"""


@pytest.fixture(scope="module")
def base_existante(tmp_path_factory):
    d = tmp_path_factory.mktemp("existante")
    env = {"DATABASE_URL": f"sqlite:///{d / 'prod.db'}", "TENANTS_FILES_ROOT": str(d / "fichiers")}
    prep = _lancer(["-c", PREPARATION_BASE_EXISTANTE], env)
    assert prep.returncode == 0, prep.stderr[-800:]
    run = _lancer(["scripts/generer_jeu_donnees.py", "--ajouter"], env)
    assert run.returncode == 0, run.stderr[-800:] + run.stdout[-400:]
    return d, env, run.stdout


def test_ajouter_respecte_l_existant_et_l_exercice_clos(base_existante):
    d, _, _ = base_existante
    c = sqlite3.connect(d / "prod.db")
    q = lambda sql: c.execute(sql).fetchall()  # noqa: E731
    # rien n'est écrit dans l'exercice clos 2025
    assert q("select count(*) from ecritures_grand_livre where date_ecriture < '2026-01-01'")[0][0] == 0
    assert q("select count(*) from factures where date_facture < '2026-01-01'")[0][0] == 0
    # ni dans les périodes clôturées (janvier à mai 2026)
    assert q("select count(*) from ecritures_grand_livre where date_ecriture < '2026-06-01'")[0][0] == 0
    # l'existant est intact et réutilisé
    assert q("select total_ttc from factures where numero='F-VTE-2026-0001'")[0][0] == 202500
    assert q("select count(*) from comptes_bancaires")[0][0] == 1
    assert q("select count(*) from axes_analytiques where code='CC-REEL'")[0][0] == 1   # l'axe existant est conservé
    assert q("select count(*) from exercices_comptables")[0][0] == 2
    assert q("select count(*) from periodes_comptables")[0][0] == 12   # 5 clôturées existantes + 7 créées
    # les données ajoutées sont identifiables et volumineuses
    assert q("select count(*) from tiers where code like 'DEMO-%'")[0][0] >= 300
    assert q("select count(*) from tiers where code='CLI-REEL'")[0][0] == 1
    for table in ("factures", "paiements", "avoirs", "devis", "ecritures_grand_livre", "transactions_bancaires", "pieces_jointes"):
        assert q(f"select count(*) from {table}")[0][0] >= 300, table
    assert q("select count(*) from (select ecriture_id from lignes_ecriture group by ecriture_id "
             "having round(sum(debit)-sum(credit),2)!=0)")[0][0] == 0


def test_ajouter_refuse_un_second_passage(base_existante):
    _, env, _ = base_existante
    r = _lancer(["scripts/generer_jeu_donnees.py", "--ajouter"], env)
    assert r.returncode != 0 and "déjà présent" in (r.stdout + r.stderr)
