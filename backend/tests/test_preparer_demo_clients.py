"""Préparation de la démo client (revue du 23 déc.) : récurrentes, ancien plan, banques, devis, plan SYSCOHADA."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
import yaml

import models
from models import CompteGeneral, TypeCompteGeneral
from scripts import preparer_demo_clients as p

NOW = datetime.now(timezone.utc)


@pytest.fixture()
def demo(db, admin_user, sample_journal):
    classes = {}
    for n in (4, 5, 7):
        c = models.ClasseComptable(numero=n, libelle=f"Classe {n}")
        db.add(c)
        db.flush()
        classes[n] = c
    spec = [("411", TypeCompteGeneral.ACTIF, 4, "SYSCOHADA"), ("706", TypeCompteGeneral.PRODUIT, 7, "SYSCOHADA"),
            ("521", TypeCompteGeneral.ACTIF, 5, "SYSCOHADA"), ("5212", TypeCompteGeneral.ACTIF, 5, "SYSCOHADA"),
            ("4110001", TypeCompteGeneral.ACTIF, 4, "PCG"), ("706000", TypeCompteGeneral.PRODUIT, 7, "PCG"),
            ("512000", TypeCompteGeneral.ACTIF, 5, "PCG")]
    cg = {}
    for numero, typ, cl, plan in spec:
        cg[numero] = CompteGeneral(numero=numero, libelle=numero, type=typ, classe_id=classes[cl].id, chart_of_accounts=plan)
        db.add(cg[numero])
    db.flush()
    tiers = models.Tiers(code="CLI-A", raison_sociale="Alpha", type="CLIENT", compte_auxiliaire_id=cg["4110001"].id)
    db.add(tiers)
    db.flush()
    e = models.EcritureGrandLivre(reference="GL-VTE-1", date_ecriture=NOW, libelle="Facture", journal_id=sample_journal.id,
                                  user_id=admin_user.id)
    e.lignes = [models.LigneEcriture(compte_id=cg["4110001"].id, debit=Decimal("202500"), credit=0),
                models.LigneEcriture(compte_id=cg["706000"].id, debit=0, credit=Decimal("202500"))]
    db.add(e)
    db.add_all([
        models.CompteBancaire(code="BNP-01", libelle="BNP Paribas (Principal)", iban="FR76", bic="BNPAFRPP", compte_gl_id=cg["512000"].id),
        models.CompteBancaire(code="QNT-01", libelle="Qonto (Frais)", iban="FR76", compte_gl_id=cg["512000"].id),
    ])
    modele = models.FactureRecurrente(libelle="Abonnement", tiers_id=tiers.id, periodicite="MENSUELLE", jour_emission=1,
                                      date_debut=NOW, prochaine_emission=NOW, is_active=True, user_id=admin_user.id)
    db.add(modele)
    db.flush()
    for i, statut in enumerate(("BROUILLON", "BROUILLON", "EMISE")):
        db.add(models.Facture(numero=f"F-{i}", type="VENTE", statut=statut, tiers_id=tiers.id, date_facture=NOW,
                              facture_recurrente_id=modele.id, user_id=admin_user.id))
    db.add(models.Facture(numero="F-MAIN", type="VENTE", statut="BROUILLON", tiers_id=tiers.id, date_facture=NOW,
                          user_id=admin_user.id))
    for numero, validite in (("DV-VALIDE", NOW + timedelta(days=10)), ("DV-PASSE", NOW - timedelta(days=10))):
        db.add(models.Devis(numero=numero, statut=models.DevisStatut.EXPIRE, tiers_id=tiers.id, date_devis=NOW - timedelta(days=20),
                            date_validite=validite, user_id=admin_user.id))
    db.commit()
    return cg, tiers


def test_recurrentes_en_pause_et_brouillons_generes_supprimes(db, demo):
    p.recurrentes(db)
    db.commit()
    assert db.query(models.FactureRecurrente).one().is_active is False
    restantes = {f.numero for f in db.query(models.Facture).all()}
    assert restantes == {"F-2", "F-MAIN"}  # l'émise et le brouillon saisi à la main restent


def test_ancien_plan_reporte_sur_411_et_706(db, demo):
    cg, tiers = demo
    p.ancien_plan(db)
    db.commit()
    comptes = {l.compte.numero for l in db.query(models.LigneEcriture).all()}
    assert comptes == {"411", "706"}
    assert db.get(models.Tiers, tiers.id).compte_auxiliaire_id == cg["411"].id
    assert db.get(CompteGeneral, cg["4110001"].id).is_active is False


def test_banques_de_demo_ivoiriennes_sur_521(db, demo):
    p.banques(db)
    db.commit()
    banques = {b.code: b for b in db.query(models.CompteBancaire).all()}
    assert set(banques) == {"BQ-01", "BQ-02"}
    assert banques["BQ-01"].compte_gl.numero == "521" and banques["BQ-01"].iban.startswith("CI")
    assert banques["BQ-02"].compte_gl.numero == "5212"
    assert all("BNP" not in b.libelle and "Qonto" not in b.libelle for b in banques.values())


def test_devis_encore_valable_remis_en_envoye(db, demo):
    p.devis(db)
    db.commit()
    statuts = {d.numero: d.statut for d in db.query(models.Devis).all()}
    assert statuts == {"DV-VALIDE": models.DevisStatut.ENVOYE, "DV-PASSE": models.DevisStatut.EXPIRE}


def test_deux_passages_ne_changent_rien_de_plus(db, demo):
    for etape in (p.recurrentes, p.ancien_plan, p.banques, p.devis):
        etape(db)
    db.commit()
    assert p.recurrentes(db).startswith("0 modèle(s)")
    assert "0 ligne(s)" in p.ancien_plan(db)
    assert "absent" in p.banques(db)
    assert p.devis(db).startswith("0 devis")


def test_plan_syscohada_caisse_en_57():
    chemin = Path(__file__).resolve().parent.parent / "seeders" / "plans" / "syscohada" / "comptes.yaml"
    comptes = {c["numero"]: c for c in yaml.safe_load(chemin.read_text(encoding="utf-8"))}
    assert comptes["57"]["libelle"] == "Caisse" and comptes["57"]["system_role"] == "CAISSE"
    assert comptes["531"]["libelle"] == "Chèques postaux" and "system_role" not in comptes["531"]
    assert comptes["58"]["libelle"] == "Virements internes"
    assert "Comités" not in comptes["422"]["libelle"]
    roles = [c["numero"] for c in comptes.values() if c.get("system_role") == "CAISSE"]
    assert roles == ["57"]
