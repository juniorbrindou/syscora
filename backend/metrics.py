"""
Métriques Prometheus par tenant — TICKET-100.

Expose un Counter et un Histogram par tenant via le label `tenant`.
Enregistrement dans main.py via le middleware de logging.
"""
from __future__ import annotations

try:
    from prometheus_client import Counter, Histogram, CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST
    _PROMETHEUS_AVAILABLE = True
except ImportError:
    _PROMETHEUS_AVAILABLE = False

import os

_ENABLED = os.getenv("PROMETHEUS_ENABLED", "false").lower() == "true" and _PROMETHEUS_AVAILABLE

if _ENABLED:
    HTTP_REQUESTS_TOTAL = Counter(
        "syscora_http_requests_total",
        "Nombre total de requêtes HTTP",
        ["tenant", "method", "path", "status_code"],
    )
    HTTP_REQUEST_DURATION_SECONDS = Histogram(
        "syscora_http_request_duration_seconds",
        "Durée des requêtes HTTP en secondes",
        ["tenant", "method"],
        buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
    )


def record_request(
    *,
    tenant: str,
    method: str,
    path: str,
    status_code: int,
    duration_seconds: float,
) -> None:
    """Incrémente les métriques pour une requête traitée."""
    if not _ENABLED:
        return

    HTTP_REQUESTS_TOTAL.labels(
        tenant=tenant,
        method=method,
        path=_normalize_path(path),
        status_code=str(status_code),
    ).inc()

    HTTP_REQUEST_DURATION_SECONDS.labels(
        tenant=tenant,
        method=method,
    ).observe(duration_seconds)


def _normalize_path(path: str) -> str:
    """Remplace les segments numériques par {id} pour limiter la cardinalité."""
    import re
    return re.sub(r"/\d+", "/{id}", path)


def metrics_response():
    """Retourne le contenu texte pour le endpoint GET /metrics."""
    if not _ENABLED:
        return None, None
    return generate_latest(), CONTENT_TYPE_LATEST
