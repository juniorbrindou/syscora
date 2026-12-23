"""Prépare la société de démonstration avant une démo à un cabinet comptable (revue du 23 déc. 2026).

  1. factures récurrentes : met en pause les modèles actifs et supprime les brouillons qu'ils ont générés ;
  2. plan SYSCOHADA : recharge le plan (57 Caisse, 531 Chèques postaux, 58 Virements internes,
     422 Personnel avances et acomptes) et déplace les lignes passées en 531 (ancienne caisse) vers 57 ;
  3. ancien plan : reporte les lignes des comptes 4110001 et 706000 sur 411 et 706, puis désactive ces comptes ;
  4. trésorerie : remplace les banques de démo françaises (BNP, Qonto, 512000) par des banques
     de démonstration sur 521 / 5212, avec un IBAN ivoirien fictif ;
  5. devis : remet en « Envoyé » les devis marqués « Expiré » alors que leur validité court encore.

Par défaut, SIMULATION : tout est annulé et le script affiche ce qu'il ferait. `--appliquer` valide.
Deux passages ne dupliquent rien.

  DATABASE_URL=... python scripts/preparer_demo_clients.py [--appliquer]
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import models  # noqa: E402

PLAN = "SYSCOHADA"

# ancien compte -> compte SYSCOHADA qui le remplace
REPORTS_ANCIEN_PLAN = {"4110001": "411", "706000": "706"}

BANQUES_DEMO = {
    # ancien code -> (nouveau code, libellé, IBAN fictif, compte GL)
    "BNP-01": ("BQ-01", "Banque principale (compte courant)", "CI93CI0001001234567890123456", "521"),
    "QNT-01": ("BQ-02", "Banque secondaire (frais)", "CI93CI0002009876543210987654", "5212"),
}


def _compte(db, numero: str) -> models.CompteGeneral | None:
    return db.query(models.CompteGeneral).filter(
        models.CompteGeneral.chart_of_accounts == PLAN, models.CompteGeneral.numero == numero
    ).first()


def _deplacer_lignes(db, source: models.CompteGeneral, cible: models.CompteGeneral) -> int:
    lignes = db.query(models.LigneEcriture).filter(models.LigneEcriture.compte_id == source.id).all()
    for ligne in lignes:
        ligne.compte_id = cible.id
    return len(lignes)


def recurrentes(db) -> str:
    actifs = db.query(models.FactureRecurrente).filter(models.FactureRecurrente.is_active == True).all()  # noqa: E712
    for m in actifs:
        m.is_active = False
    brouillons = db.query(models.Facture).filter(
        models.Facture.facture_recurrente_id.isnot(None), models.Facture.statut == "BROUILLON"
    ).all()
    par_modele: dict[int, int] = {}
    for f in brouillons:
        par_modele[f.facture_recurrente_id] = par_modele.get(f.facture_recurrente_id, 0) + 1
        db.delete(f)
    doublons = sum(1 for n in par_modele.values() if n > 1)
    return (f"{len(actifs)} modèle(s) mis en pause, {len(brouillons)} brouillon(s) généré(s) supprimé(s) "
            f"({doublons} modèle(s) avaient plusieurs brouillons)")


def plan_syscohada(db) -> str:
    from seeders.plans.syscohada_seeder import SyscohadaSeeder

    SyscohadaSeeder().run(db)
    ancienne_caisse, caisse = _compte(db, "531"), _compte(db, "57")
    n = _deplacer_lignes(db, ancienne_caisse, caisse) if ancienne_caisse and caisse else 0
    return f"plan rechargé, {n} ligne(s) déplacée(s) de 531 vers 57"


def ancien_plan(db) -> str:
    out = []
    for ancien, nouveau in REPORTS_ANCIEN_PLAN.items():
        src = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == ancien).first()
        cible = _compte(db, nouveau)
        if not src or not cible:
            out.append(f"{ancien} : absent, rien à faire")
            continue
        n = _deplacer_lignes(db, src, cible)
        for champ in ("compte_client_id", "compte_fournisseur_id", "compte_auxiliaire_id"):
            for t in db.query(models.Tiers).filter(getattr(models.Tiers, champ) == src.id).all():
                setattr(t, champ, cible.id)
        src.is_active = False
        out.append(f"{ancien} -> {nouveau} : {n} ligne(s)")
    return ", ".join(out)


def banques(db) -> str:
    out = []
    for ancien, (code, libelle, iban, numero) in BANQUES_DEMO.items():
        b = db.query(models.CompteBancaire).filter(models.CompteBancaire.code == ancien).first()
        gl = _compte(db, numero)
        if not b:
            out.append(f"{ancien} : absent")
            continue
        if not gl:
            raise SystemExit(f"Refus : compte {numero} absent du plan {PLAN}.")
        b.code, b.libelle, b.iban, b.bic, b.compte_gl_id = code, libelle, iban, None, gl.id
        out.append(f"{ancien} -> {code} ({numero})")
    return ", ".join(out)


def devis(db) -> str:
    now = datetime.now(timezone.utc)
    if db.bind.dialect.name == "sqlite":
        now = now.replace(tzinfo=None)
    rows = db.query(models.Devis).filter(
        models.Devis.statut == models.DevisStatut.EXPIRE, models.Devis.date_validite >= now
    ).all()
    for d in rows:
        d.statut = models.DevisStatut.ENVOYE
    return f"{len(rows)} devis remis en « Envoyé »"


ETAPES = (
    ("Factures récurrentes", recurrentes),
    ("Plan SYSCOHADA", plan_syscohada),
    ("Ancien plan", ancien_plan),
    ("Banques", banques),
    ("Devis", devis),
)


def preparer(db) -> list[str]:
    return [f"{nom} : {etape(db)}" for nom, etape in ETAPES]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--appliquer", action="store_true", help="valide les changements (sinon simulation)")
    a = ap.parse_args()

    from database import SessionLocal
    db = SessionLocal()
    try:
        for ligne in preparer(db):
            print(ligne)
        if a.appliquer:
            db.commit()
            print("Appliqué.")
        else:
            db.rollback()
            print("Simulation : rien n'a été écrit (ajouter --appliquer).")
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
