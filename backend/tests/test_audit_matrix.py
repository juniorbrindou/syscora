"""Matrice de couverture audit Epic 2."""
from models import ActionAudit


def test_export_action_in_enum():
    assert ActionAudit.EXPORT.value == "EXPORT"


def test_audit_actions_epic2():
    expected = {"CREATE", "UPDATE", "DELETE", "LOGIN", "LOGOUT", "EXPORT"}
    assert {a.value for a in ActionAudit} == expected
