"""Numérotation : max + 1 (et non comptage), robuste aux suppressions."""
import models
from services.reference_service import prochaine_reference


def _ecriture(db, admin_user, ref):
    j = db.query(models.Journal).first()
    if not j:
        j = models.Journal(code="OD", libelle="OD", type=models.TypeJournal.OPERATIONS_DIVERSES)
        db.add(j)
        db.flush()
    from datetime import datetime, timezone
    db.add(models.EcritureGrandLivre(reference=ref, date_ecriture=datetime(2026, 1, 5, tzinfo=timezone.utc),
                                     libelle="t", journal_id=j.id, user_id=admin_user.id))
    db.flush()


def test_premiere_reference(db):
    assert prochaine_reference(db, models.EcritureGrandLivre.reference, "GL-OD-20260105", 4) == "GL-OD-20260105-0001"


def test_apres_suppression_pas_de_collision(db, admin_user):
    for n in (1, 2, 3):
        _ecriture(db, admin_user, f"GL-OD-20260105-{n:04d}")
    db.query(models.EcritureGrandLivre).filter(models.EcritureGrandLivre.reference == "GL-OD-20260105-0001").delete()
    db.flush()
    # le comptage donnerait 0003 (déjà pris) ; le maximum donne 0004
    assert prochaine_reference(db, models.EcritureGrandLivre.reference, "GL-OD-20260105", 4) == "GL-OD-20260105-0004"
