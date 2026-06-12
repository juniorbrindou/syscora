import json
import logging
import os
import re
from datetime import datetime, timezone

_SENSITIVE_PARAM_RE = re.compile(
    r"(?i)(password|token|secret|key|api_key|access_token|refresh_token|email)=([^&\s]*)"
)
_PATH_MAX_LEN = 200


def _scrub_path(path: str) -> str:
    """Masque les valeurs des query params sensibles et tronque le path."""
    scrubbed = _SENSITIVE_PARAM_RE.sub(r"\1=***", path)
    return scrubbed[:_PATH_MAX_LEN]


class SensitiveDataFilter(logging.Filter):
    """Masque les champs sensibles dans les enregistrements de log."""

    def filter(self, record: logging.LogRecord) -> bool:
        if hasattr(record, "path"):
            record.path = _scrub_path(record.path)
        if hasattr(record, "message"):
            record.message = _SENSITIVE_PARAM_RE.sub(r"\1=***", str(record.message))
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "trace_id"):
            payload["trace_id"] = record.trace_id
        if hasattr(record, "tenant"):
            payload["tenant"] = record.tenant
        if hasattr(record, "method"):
            payload["method"] = record.method
        if hasattr(record, "path"):
            payload["path"] = record.path
        if hasattr(record, "status_code"):
            payload["status_code"] = record.status_code
        if hasattr(record, "duration_ms"):
            payload["duration_ms"] = record.duration_ms
        return json.dumps(payload, ensure_ascii=False)


class DefaultFieldsFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "trace_id"):
            record.trace_id = "-"
        if not hasattr(record, "tenant"):
            record.tenant = "-"
        return True


def configure_logging() -> None:
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    handler = logging.StreamHandler()
    if os.getenv("LOG_FORMAT", "").lower() == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s [%(name)s] trace_id=%(trace_id)s tenant=%(tenant)s %(message)s"
            )
        )
    handler.addFilter(DefaultFieldsFilter())
    handler.addFilter(SensitiveDataFilter())

    root_logger.handlers.clear()
    root_logger.addHandler(handler)
