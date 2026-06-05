"""Tests blocage saisie sur période clôturée — TICKET-003."""
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException

import models
from periode_service import assert_date_ecriture_autorisee, date_in_periode, find_closed_periode_for_date


@pytest.fixture()
def periode_q1(db):
    p = models.PeriodeComptable(
        libelle="T1 2026",
        exercice=2026,
        mois_debut=1,
        mois_fin=3,
        is_closed=False,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


class TestPeriodeService:
    def test_date_in_periode_q1(self, periode_q1):
        assert date_in_periode(datetime(2026, 2, 15, tzinfo=timezone.utc), periode_q1)
        assert not date_in_periode(datetime(2026, 4, 15, tzinfo=timezone.utc), periode_q1)

    def test_closed_periode_blocks_date(self, db, periode_q1):
        periode_q1.is_closed = True
        db.commit()

        with pytest.raises(HTTPException) as exc:
            assert_date_ecriture_autorisee(db, datetime(2026, 2, 15, tzinfo=timezone.utc))
        assert "T1 2026" in exc.value.detail
        assert exc.value.status_code == 400

    def test_open_periode_allows_date(self, db, periode_q1):
        assert_date_ecriture_autorisee(db, datetime(2026, 2, 15, tzinfo=timezone.utc))

    def test_date_without_periode_allowed(self, db):
        assert_date_ecriture_autorisee(db, datetime(2026, 8, 1, tzinfo=timezone.utc))

    def test_find_closed_periode(self, db, periode_q1):
        periode_q1.is_closed = True
        db.commit()
        found = find_closed_periode_for_date(db, datetime(2026, 3, 31, tzinfo=timezone.utc))
        assert found is not None
        assert found.id == periode_q1.id
