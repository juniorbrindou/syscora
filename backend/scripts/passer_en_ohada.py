"""Prépare un tenant existant pour la Côte d'Ivoire (SYSCOHADA, FCFA, TVA 18 %).

Ajoute (sans rien supprimer) :
  - les taux de TVA 9 % et 18 % s'ils n'existent pas ;
  - le pays CI et la devise XOF dans les paramètres société (si vides) ;
  - le plan comptable actif SYSCOHADA (--plan : les comptes SYSCOHADA doivent déjà être seedés).

Les anciens taux (5,5 / 10 / 20 %) sont conservés : les factures existantes y font référence.

Usage (depuis backend/, avec DATABASE_URL du tenant visé) :
    python scripts/passer_en_ohada.py                # simulation
    python scripts/passer_en_ohada.py --apply        # applique
    python scripts/passer_en_ohada.py --apply --plan # applique + bascule le plan actif
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import models  # noqa: E402
from database import _fallback_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

NOUVEAUX_TAUX = [(9.0, "TVA 9% — Taux réduit"), (18.0, "TVA 18% — Taux normal")]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--plan", action="store_true", help="bascule aussi le plan comptable actif sur SYSCOHADA")
    args = parser.parse_args()

    db = sessionmaker(bind=_fallback_engine)()
    try:
        existants = {float(t.taux) for t in db.query(models.TauxTVA).all()}
        for taux, libelle in NOUVEAUX_TAUX:
            if taux not in existants:
                print(f"+ taux de TVA {taux} % ({libelle})")
                if args.apply:
                    db.add(models.TauxTVA(taux=taux, libelle=libelle))

        societe = db.query(models.ParametresSociete).filter(models.ParametresSociete.id == 1).first()
        if societe:
            for champ, valeur in (("pays", "CI"), ("devise", "XOF")):
                if not getattr(societe, champ):
                    print(f"+ société.{champ} = {valeur}")
                    if args.apply:
                        setattr(societe, champ, valeur)

        if args.plan:
            nb = db.query(models.CompteGeneral).filter(models.CompteGeneral.chart_of_accounts == "SYSCOHADA").count()
            if nb == 0:
                print("! aucun compte SYSCOHADA en base : lancez d'abord le seeder du plan SYSCOHADA.")
            else:
                setting = db.query(models.GlobalSetting).filter(models.GlobalSetting.key == "plan_comptable").first()
                print("+ plan comptable actif = SYSCOHADA")
                if args.apply:
                    if setting:
                        setting.value = "SYSCOHADA"
                    else:
                        db.add(models.GlobalSetting(key="plan_comptable", value="SYSCOHADA"))

        if args.apply:
            db.commit()
            print("Appliqué.")
        else:
            print("Simulation : rien n'a été modifié. Relancer avec --apply.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
