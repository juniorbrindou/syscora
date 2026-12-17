"""Aligne les libellés des comptes analytiques sur ceux du plan comptable actif.

Un compte analytique dont le code existe dans le plan général (ex. 601000) prend le libellé
du plan, pour qu'un même numéro n'ait qu'un seul libellé d'un écran à l'autre.

Usage (depuis backend/, avec DATABASE_URL du tenant visé) :
    python scripts/aligner_libelles_comptes.py          # simulation : affiche les écarts
    python scripts/aligner_libelles_comptes.py --apply  # applique et commit
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import models  # noqa: E402
from database import _fallback_engine  # noqa: E402
from plan_compte_service import get_active_plan  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="applique les changements (sinon simulation)")
    args = parser.parse_args()

    db = sessionmaker(bind=_fallback_engine)()
    try:
        plan = get_active_plan(db)
        generaux = {
            c.numero: c.libelle
            for c in db.query(models.CompteGeneral).filter(models.CompteGeneral.chart_of_accounts == plan.value)
        }
        ecarts = 0
        for analytique in db.query(models.CompteAnalytique).order_by(models.CompteAnalytique.code):
            cible = generaux.get(analytique.code)
            if cible and cible != analytique.libelle:
                ecarts += 1
                print(f"{analytique.code}: « {analytique.libelle} » -> « {cible} »")
                if args.apply:
                    analytique.libelle = cible
        if args.apply:
            db.commit()
            print(f"{ecarts} libellé(s) aligné(s) (plan {plan.value}).")
        else:
            print(f"{ecarts} écart(s) (plan {plan.value}). Simulation : rien n'a été modifié, relancer avec --apply.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
