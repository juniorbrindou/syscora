"""Tests export FEC et audit."""
from models import ActionAudit, AuditLog


class TestRapportsFecAudit:
    def test_fec_export_creates_audit_log(self, api_client, auth_headers, db):
        resp = api_client.get("/api/rapports/fec?exercice=2026", headers=auth_headers)
        assert resp.status_code == 200
        assert "text/plain" in resp.headers.get("content-type", "")

        audit = (
            db.query(AuditLog)
            .filter(
                AuditLog.action == ActionAudit.EXPORT,
                AuditLog.resource_type == "Rapport",
                AuditLog.resource_id == "2026",
            )
            .order_by(AuditLog.id.desc())
            .first()
        )
        assert audit is not None
        assert "Export FEC" in audit.details
