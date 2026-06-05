import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

import models
import schemas
from admin_seed import ADMIN_EMAIL, ADMIN_FULL_NAME, resolve_admin_initial_password
from auth import hash_password
from config import ALLOWED_HOSTS, CORS_ORIGINS, EXPOSE_ERROR_DETAILS, IS_PRODUCTION
from csrf import CSRFMiddleware
from database import Base, SessionLocal, engine
from logging_config import configure_logging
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
from seeders import seed_all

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


def _seed_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Admin user
        if not db.query(models.User).first():
            admin_password = resolve_admin_initial_password()
            admin = models.User(
                email=ADMIN_EMAIL,
                full_name=ADMIN_FULL_NAME,
                hashed_password=hash_password(admin_password),
                role=models.RoleEnum.ADMIN,
                is_email_verified=True,
            )
            db.add(admin)
            db.flush()

            # Demo comptes analytiques
            comptes_data = [
                ("601000", "Achats de marchandises", models.TypeCompte.CHARGE),
                ("621000", "Personnel extérieur", models.TypeCompte.CHARGE),
                ("626000", "Frais postaux et télécom", models.TypeCompte.CHARGE),
                ("641000", "Rémunérations du personnel", models.TypeCompte.CHARGE),
                ("701000", "Ventes de produits finis", models.TypeCompte.PRODUIT),
                ("706000", "Prestations de services", models.TypeCompte.PRODUIT),
            ]
            comptes = []
            for code, libelle, typ in comptes_data:
                c = models.CompteAnalytique(code=code, libelle=libelle, type=typ)
                db.add(c)
                comptes.append(c)
            db.flush()

            # Demo axes analytiques
            axes_data = [
                ("CC-IT", "Centre IT & Infra", models.TypeAxe.CENTRE_COUT),
                ("CC-MKT", "Marketing & Com", models.TypeAxe.CENTRE_COUT),
                ("CC-RH", "Ressources Humaines", models.TypeAxe.CENTRE_COUT),
                ("PRJ-ALPHA", "Projet Alpha", models.TypeAxe.PROJET),
                ("PRJ-BETA", "Projet Beta", models.TypeAxe.PROJET),
                ("DEPT-FINANCE", "Direction Financière", models.TypeAxe.DEPARTEMENT),
            ]
            axes = []
            for code, libelle, typ in axes_data:
                a = models.AxeAnalytique(code=code, libelle=libelle, type=typ)
                db.add(a)
                axes.append(a)
            db.flush()

            # Demo écritures analytiques
            from datetime import datetime, timezone
            demo_ecritures = [
                (datetime(2026, 1, 15, tzinfo=timezone.utc), "Achat matériel IT", 12500.00, models.SensEcriture.DEBIT, comptes[0], axes[0]),
                (datetime(2026, 2, 3, tzinfo=timezone.utc), "Campagne LinkedIn", 3200.00, models.SensEcriture.DEBIT, comptes[1], axes[1]),
                (datetime(2026, 2, 28, tzinfo=timezone.utc), "Salaires Fév 2026", 45000.00, models.SensEcriture.DEBIT, comptes[3], axes[2]),
                (datetime(2026, 3, 10, tzinfo=timezone.utc), "Prestation client A", 28000.00, models.SensEcriture.CREDIT, comptes[5], axes[3]),
                (datetime(2026, 3, 20, tzinfo=timezone.utc), "Frais télécom Mars", 850.00, models.SensEcriture.DEBIT, comptes[2], axes[0]),
                (datetime(2026, 4, 5, tzinfo=timezone.utc), "Vente produit B", 15000.00, models.SensEcriture.CREDIT, comptes[4], axes[4]),
                (datetime(2026, 4, 30, tzinfo=timezone.utc), "Salaires Avr 2026", 47000.00, models.SensEcriture.DEBIT, comptes[3], axes[2]),
                (datetime(2026, 5, 2, tzinfo=timezone.utc), "Mission conseil externe", 6500.00, models.SensEcriture.DEBIT, comptes[1], axes[5]),
                (datetime(2026, 5, 8, tzinfo=timezone.utc), "Prestation client B", 32000.00, models.SensEcriture.CREDIT, comptes[5], axes[3]),
            ]
            for i, (date, libelle, montant, sens, compte, axe) in enumerate(demo_ecritures, start=1):
                e = models.EcritureAnalytique(
                    reference=f"ECR-{date.strftime('%Y%m%d')}-{i:05d}",
                    date_ecriture=date,
                    libelle=libelle,
                    montant=montant,
                    sens=sens,
                    devise="EUR",
                    compte_id=compte.id,
                    axe_id=axe.id,
                    user_id=admin.id,
                )
                db.add(e)
            db.flush()

        seed_all(db)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _seed_db()
    yield


app = FastAPI(
    title="Syscora API",
    description="API de comptabilité analytique Syscora",
    version="2.0.0",
    lifespan=lifespan,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

if IS_PRODUCTION:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)

app.add_middleware(CSRFMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Requested-With"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    trace_id = _request_trace_id(request)
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.exception(
            "request failed",
            extra={
                "trace_id": trace_id,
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
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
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
    msg = first.get("msg", "Données invalides")
    human_msg = f"Champ '{field}' : {msg}" if field else msg
    error_detail = schemas.ErrorDetail(code="VALIDATION_ERROR")
    if EXPOSE_ERROR_DETAILS:
        error_detail.detail = str(errors)
    body = schemas.ErrorResponse(
        message=human_msg,
        error=error_detail,
        trace_id=trace,
    )
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=body.model_dump())


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    trace = _request_trace_id(request)
    logger.exception("Unhandled exception", extra={"trace_id": trace})
    error_detail = schemas.ErrorDetail(code="INTERNAL_SERVER_ERROR")
    if EXPOSE_ERROR_DETAILS:
        error_detail.detail = str(exc)
    body = schemas.ErrorResponse(
        message="Une erreur interne est survenue. Veuillez réessayer ou contacter le support.",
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


@app.get("/")
def root():
    return {"message": "Syscora API v2.0", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}
