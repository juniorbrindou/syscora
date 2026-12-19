"""Numérotation séquentielle sans collision : max existant + 1, sérialisée par préfixe sous PostgreSQL."""
from sqlalchemy import func, text
from sqlalchemy.orm import Session


def prochaine_reference(db: Session, colonne, prefixe: str, largeur: int) -> str:
    """Retourne `{prefixe}-{n:0largeur}` avec n = plus grand suffixe existant + 1.

    Sous PostgreSQL, un verrou consultatif de transaction par préfixe empêche deux requêtes
    concurrentes de calculer la même référence ; il est libéré au commit ou au rollback.
    """
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:cle))"), {"cle": prefixe})
    dernier = db.query(func.max(colonne)).filter(colonne.like(f"{prefixe}-%")).scalar()
    n = 0
    if dernier:
        try:
            n = int(dernier.rsplit("-", 1)[1])
        except (IndexError, ValueError):
            n = db.query(func.count(colonne)).filter(colonne.like(f"{prefixe}-%")).scalar() or 0
    return f"{prefixe}-{n + 1:0{largeur}d}"
