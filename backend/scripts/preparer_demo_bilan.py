"""Rend la société de démonstration présentable à un comptable (SYSCOHADA).

  1. remplace un nom de marque réelle dans les libellés de comptes et de tiers (défaut : Samsung -> Alpha) ;
  2. passe une écriture d'ouverture (OD) : capital social et immobilisations contre la banque.

Par défaut, SIMULATION : tout est annulé. `--appliquer` valide. Deux passages ne dupliquent rien.

  DATABASE_URL=... python scripts/preparer_demo_bilan.py [--appliquer] [--date AAAA-MM-JJ] [--marque X --remplacement Y]
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import models  # noqa: E402
from services.reference_service import prochaine_reference  # noqa: E402

LIBELLE_OUVERTURE = "Écriture d'ouverture — capital et immobilisations (démo)"

# (compte, débit, crédit) — équilibrée : 305 000 000 de capital contre 205 000 000 d'immobilisations et 100 000 000 en banque
OUVERTURE = [
    ("213", Decimal("120000000"), Decimal("0")),
    ("232", Decimal("40000000"), Decimal("0")),
    ("234", Decimal("15000000"), Decimal("0")),
    ("244", Decimal("30000000"), Decimal("0")),
    ("521", Decimal("100000000"), Decimal("0")),
    ("101", Decimal("0"), Decimal("305000000")),
]


def _remplacer(texte: str, marque: str, remplacement: str) -> str:
    import re
    return re.sub(re.escape(marque), remplacement, texte, flags=re.IGNORECASE).strip()


def renommer_marque(db, marque: str, remplacement: str) -> dict:
    comptes = db.query(models.CompteGeneral).filter(models.CompteGeneral.libelle.ilike(f"%{marque}%")).all()
    for c in comptes:
        c.libelle = _remplacer(c.libelle, marque, remplacement)
    tiers = db.query(models.Tiers).filter(models.Tiers.raison_sociale.ilike(f"%{marque}%")).all()
    for t in tiers:
        t.raison_sociale = _remplacer(t.raison_sociale, marque, remplacement)
    return {"comptes": len(comptes), "tiers": len(tiers)}


def date_ouverture(db, date: datetime | None) -> datetime:
    if date:
        return date
    derniere = (db.query(models.PeriodeComptable).filter(models.PeriodeComptable.is_closed == True)  # noqa: E712
                .order_by(models.PeriodeComptable.exercice.desc(), models.PeriodeComptable.mois_fin.desc()).first())
    if derniere:
        return datetime(derniere.exercice + derniere.mois_fin // 12, derniere.mois_fin % 12 + 1, 1, tzinfo=timezone.utc)
    return datetime(datetime.now(timezone.utc).year, 1, 1, tzinfo=timezone.utc)


def passer_ouverture(db, date: datetime | None) -> bool:
    if db.query(models.EcritureGrandLivre).filter(models.EcritureGrandLivre.libelle == LIBELLE_OUVERTURE).first():
        return False
    date = date_ouverture(db, date)
    cg = {c.numero: c for c in db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.in_([n for n, _, _ in OUVERTURE]),
                                                                       models.CompteGeneral.chart_of_accounts == "SYSCOHADA").all()}
    manquants = [n for n, _, _ in OUVERTURE if n not in cg]
    if manquants:
        raise SystemExit(f"Refus : comptes SYSCOHADA absents du plan : {', '.join(manquants)}")
    journal = db.query(models.Journal).filter(models.Journal.code == "OD").first()
    if not journal:
        raise SystemExit("Refus : journal OD absent.")
    periode = (db.query(models.PeriodeComptable).filter(models.PeriodeComptable.exercice == date.year,
                                                         models.PeriodeComptable.mois_debut <= date.month,
                                                         models.PeriodeComptable.mois_fin >= date.month).first())
    if periode and periode.is_closed:
        raise SystemExit(f"Refus : la période « {periode.libelle} » est clôturée.")
    user = db.query(models.User).order_by(models.User.id).first()
    e = models.EcritureGrandLivre(
        reference=prochaine_reference(db, models.EcritureGrandLivre.reference, f"GL-OD-{date.year}", 5),
        date_ecriture=date, libelle=LIBELLE_OUVERTURE, journal_id=journal.id, user_id=user.id)
    e.lignes = [models.LigneEcriture(compte_id=cg[n].id, debit=d, credit=c) for n, d, c in OUVERTURE]
    db.add(e)
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--appliquer", action="store_true", help="valide les changements (sinon simulation)")
    ap.add_argument("--date", help="date de l'écriture d'ouverture (défaut : lendemain de la dernière période clôturée)")
    ap.add_argument("--marque", default="Samsung")
    ap.add_argument("--remplacement", default="Alpha")
    a = ap.parse_args()

    from database import SessionLocal
    db = SessionLocal()
    try:
        date = datetime.strptime(a.date, "%Y-%m-%d").replace(tzinfo=timezone.utc) if a.date else None
        r = renommer_marque(db, a.marque, a.remplacement)
        o = passer_ouverture(db, date)
        print(f"Renommés : {r['comptes']} compte(s), {r['tiers']} tiers. Écriture d'ouverture : {'créée' if o else 'déjà présente'}.")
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
