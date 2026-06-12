from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session


def generate_reference(
    prefix: str,
    db: Session,
    model,
    column_name: str,
    ref_date: Optional[datetime] = None,
    width: int = 5,
) -> str:
    """
    Génère une référence unique au format PREFIX-YYYYMMDD-NNNNN.

    Thread-safe : verrouille en lecture les lignes du jour avant de compter,
    garantissant qu'aucune transaction concurrente ne lit le même compteur.
    """
    date = ref_date if ref_date else datetime.now(timezone.utc)
    date_str = date.strftime("%Y%m%d")
    pattern = f"{prefix}-{date_str}-%"
    column = getattr(model, column_name)

    count = (
        db.query(func.count())
        .select_from(model)
        .filter(column.like(pattern))
        .with_for_update()
        .scalar()
    ) or 0

    return f"{prefix}-{date_str}-{count + 1:0{width}d}"


def generate_reference_ecriture(db: Session, ref_date: Optional[datetime] = None) -> str:
    import models
    return generate_reference("ECR", db, models.EcritureAnalytique, "reference", ref_date)


def generate_numero_avoir(db: Session, ref_date: Optional[datetime] = None) -> str:
    import models
    return generate_reference("AV", db, models.Avoir, "numero_avoir", ref_date)


def generate_numero_facture(db: Session, type_facture: str, ref_date: Optional[datetime] = None) -> str:
    """
    Génère un numéro de facture au format F-{VTE|ACH}-YYYY-NNNN.
    Logique spécifique : préfixe dépendant du type, compteur annuel sur 4 chiffres.
    """
    import models
    date = ref_date if ref_date else datetime.now(timezone.utc)
    prefix = "VTE" if type_facture == "VENTE" else "ACH"
    year = date.strftime("%Y")
    pattern = f"F-{prefix}-{year}-%"

    count = (
        db.query(func.count())
        .select_from(models.Facture)
        .filter(models.Facture.numero.like(pattern))
        .with_for_update()
        .scalar()
    ) or 0

    return f"F-{prefix}-{year}-{count + 1:04d}"
