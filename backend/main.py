import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from exceptions import SyscoraException

import schemas
from config import ALLOWED_HOSTS, CORS_ORIGINS, EXPOSE_ERROR_DETAILS, IS_PRODUCTION, validate_production_config

validate_production_config()
from messages import ErrorMsg
from csrf import CSRFMiddleware
from logging_config import configure_logging
from metrics import record_request, metrics_response
from tenant_middleware import TenantMiddleware
from router_auth import router as auth_router
from router_axes import router as axes_router
from router_comptes import router as comptes_router
from router_dashboard import router as dashboard_router
from router_ecritures import router as ecritures_router
from router_analytique import router as analytique_router
from router_lettrage import router as lettrage_router
from router_paiements import router as paiements_router
from router_periodes import router as periodes_router
from router_rapports import router as rapports_router
from router_tresorerie import router as tresorerie_router
from router_budget import router as budget_router
from router_revision_budget import router as revision_budget_router
from router_facturation import router as facturation_router
from router_grand_livre import router as grand_livre_router
from router_me import router as me_router
from router_menu import router as menu_router
from router_pcg import router as pcg_router
from router_parametres_societe import router as parametres_societe_router
from router_tiers import router as tiers_router
from router_users import router as users_router
from router_superadmin import router as superadmin_router
from router_regles_repartition import router as regles_repartition_router
from router_exercices import router as exercices_router
from router_rapports_analytiques import router as rapports_analytiques_router
from router_avoirs import router as avoirs_router
from router_relances import router as relances_router
from router_articles import router as articles_router
from router_devis import router as devis_router
from router_factures_recurrentes import router as factures_recurrentes_router
from router_pieces_jointes import router as pieces_jointes_router

_HTTP_ERROR_CODES: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_SERVER_ERROR",
}

configure_logging()
logger = logging.getLogger("syscora.api")


def _request_trace_id(request: Request) -> str:
    trace_id = getattr(request.state, "trace_id", None)
    if trace_id:
        return trace_id
    trace_id = str(uuid.uuid4())
    request.state.trace_id = trace_id
    return trace_id


def _init_master_db() -> None:
    """Initialise la base de données master (tables + super-admin initial)."""
    from master_database import init_master_db
    from master_database import MasterSessionLocal
    from seeders.master_seed import seed_superadmin, seed_default_tenant
    import os

    init_master_db()
    master_db = MasterSessionLocal()
    try:
        seed_superadmin(master_db)

        # En dev / transition v2→v3 : crée le tenant 'default' s'il n'existe pas
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres@localhost:5432/syscora")
        files_root = os.getenv("TENANTS_FILES_ROOT", "./tenants")
        seed_default_tenant(master_db, existing_db_url=db_url, files_root=files_root)
    except Exception:
        master_db.rollback()
        raise
    finally:
        master_db.close()


def _init_fallback_db() -> None:
    """Initialise la DB fallback mono-tenant (dev / rétro-compatibilité)."""
    from database import Base, _fallback_engine
    from seeders import seed_all
    from sqlalchemy.orm import sessionmaker

    Base.metadata.create_all(bind=_fallback_engine)
    Session = sessionmaker(bind=_fallback_engine, autocommit=False, autoflush=False)
    db = Session()
    try:
        seed_all(db)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _start_recurrence_scheduler():
    """Job quotidien de génération des factures récurrentes (TICKET-162).

    Chaque worker gunicorn démarre son scheduler ; l'advisory lock PostgreSQL
    dans run_scheduled_generation garantit une exécution unique.
    """
    from apscheduler.schedulers.background import BackgroundScheduler
    from recurrence_service import run_scheduled_generation

    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        run_scheduled_generation,
        trigger="cron",
        hour=6,
        minute=0,
        id="factures_recurrentes",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    return scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    _init_master_db()
    _init_fallback_db()
    scheduler = None
    if os.getenv("DISABLE_SCHEDULER", "").lower() not in ("1", "true", "yes"):
        scheduler = _start_recurrence_scheduler()
    yield
    if scheduler:
        scheduler.shutdown(wait=False)
    # Ferme tous les engines tenant à l'arrêt
    from tenant_registry import tenant_registry
    tenant_registry.close_all()


app = FastAPI(
    title="Syscora API",
    description="API de comptabilité analytique Syscora — Multi-Tenant v3.0",
    version="4.0.0",
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

if IS_PRODUCTION:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

app.add_middleware(TenantMiddleware)
app.add_middleware(CSRFMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Requested-With", "X-Tenant-ID"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    trace_id = _request_trace_id(request)
    tenant_slug = getattr(request.state, "tenant_slug", None) or "master"
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.exception(
            "request failed",
            extra={
                "trace_id": trace_id,
                "tenant": tenant_slug,
                "method": request.method,
                "path": request.url.path,
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
                "duration_ms": duration_ms,
            },
        )
        raise

    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    logger.info(
        "request completed",
        extra={
            "trace_id": trace_id,
            "tenant": tenant_slug,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    record_request(
        tenant=tenant_slug,
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_seconds=duration_ms / 1000,
    )
    response.headers["X-Trace-Id"] = trace_id
    return response


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    trace = _request_trace_id(request)
    error_code = _HTTP_ERROR_CODES.get(exc.status_code, "HTTP_ERROR")
    body = schemas.ErrorResponse(
        message=str(exc.detail),
        error=schemas.ErrorDetail(code=error_code, detail=f"HTTP {exc.status_code}"),
        trace_id=trace,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=body.model_dump(),
        headers=dict(exc.headers) if exc.headers else None,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    trace = _request_trace_id(request)
    errors = exc.errors()
    first = errors[0] if errors else {}
    field = " → ".join(str(loc) for loc in first.get("loc", []))
    msg = first.get("msg", ErrorMsg.VALIDATION_ERROR_DEFAULT)
    human_msg = f"Champ '{field}' : {msg}" if field else msg
    error_detail = schemas.ErrorDetail(code="VALIDATION_ERROR")
    if EXPOSE_ERROR_DETAILS:
        error_detail.detail = str(errors)
    body = schemas.ErrorResponse(message=human_msg, error=error_detail, trace_id=trace)
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=body.model_dump())


@app.exception_handler(SyscoraException)
async def syscora_exception_handler(request: Request, exc: SyscoraException):
    trace = _request_trace_id(request)
    body = schemas.ErrorResponse(
        message=exc.detail,
        error=schemas.ErrorDetail(code=exc.error_code, detail=f"HTTP {exc.status_code}"),
        trace_id=trace,
    )
    return JSONResponse(status_code=exc.status_code, content=body.model_dump())


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    trace = _request_trace_id(request)
    logger.exception("Unhandled exception", extra={"trace_id": trace})
    error_detail = schemas.ErrorDetail(code="INTERNAL_SERVER_ERROR")
    if EXPOSE_ERROR_DETAILS:
        error_detail.detail = str(exc)
    body = schemas.ErrorResponse(
        message=ErrorMsg.INTERNAL_SERVER_ERROR,
        error=error_detail,
        trace_id=trace,
    )
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=body.model_dump())


API_PREFIX = "/api"
app.include_router(auth_router, prefix=API_PREFIX)
app.include_router(me_router, prefix=API_PREFIX)
app.include_router(comptes_router, prefix=API_PREFIX)
app.include_router(axes_router, prefix=API_PREFIX)
app.include_router(ecritures_router, prefix=API_PREFIX)
app.include_router(dashboard_router, prefix=API_PREFIX)
app.include_router(menu_router, prefix=API_PREFIX)
app.include_router(users_router, prefix=API_PREFIX)
app.include_router(pcg_router, prefix=API_PREFIX)
app.include_router(parametres_societe_router, prefix=API_PREFIX)
app.include_router(grand_livre_router, prefix=API_PREFIX)
app.include_router(tiers_router, prefix=API_PREFIX)
app.include_router(facturation_router, prefix=API_PREFIX)
app.include_router(analytique_router, prefix=API_PREFIX)
app.include_router(budget_router, prefix=API_PREFIX)
app.include_router(revision_budget_router, prefix=API_PREFIX)
app.include_router(tresorerie_router, prefix=API_PREFIX)
app.include_router(periodes_router, prefix=API_PREFIX)
app.include_router(rapports_router, prefix=API_PREFIX)
app.include_router(lettrage_router, prefix=API_PREFIX)
app.include_router(paiements_router, prefix=API_PREFIX)
app.include_router(superadmin_router, prefix=API_PREFIX)
app.include_router(regles_repartition_router, prefix=API_PREFIX)
app.include_router(exercices_router, prefix=API_PREFIX)
app.include_router(rapports_analytiques_router, prefix=API_PREFIX)
app.include_router(avoirs_router, prefix=API_PREFIX)
app.include_router(relances_router, prefix=API_PREFIX)
app.include_router(articles_router, prefix=API_PREFIX)
app.include_router(devis_router, prefix=API_PREFIX)
app.include_router(factures_recurrentes_router, prefix=API_PREFIX)
app.include_router(pieces_jointes_router, prefix=API_PREFIX)


@app.get("/", include_in_schema=False)
def root():
    if IS_PRODUCTION:
        return {"message": "Syscora API v3.0 — Multi-Tenant"}
    return RedirectResponse(url="/docs")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/disk")
def health_disk():
    import shutil
    stat = shutil.disk_usage("/")
    free_gb = round(stat.free / (1024 ** 3), 2)
    used_pct = round((stat.used / stat.total) * 100, 1)
    status = "ok"
    if free_gb < 2 or used_pct > 80:
        status = "warning"
    if free_gb < 0.5 or used_pct > 95:
        status = "critical"
    return {"status": status, "free_gb": free_gb, "used_pct": used_pct, "total_gb": round(stat.total / (1024 ** 3), 2)}


@app.get("/metrics")
def metrics():
    from fastapi.responses import Response as FastAPIResponse
    content, content_type = metrics_response()
    if content is None:
        return {"error": "Prometheus non activé (PROMETHEUS_ENABLED=true requis)"}
    return FastAPIResponse(content=content, media_type=content_type)
