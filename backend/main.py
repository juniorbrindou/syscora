import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import models
import schemas
from auth import hash_password
from database import Base, SessionLocal, engine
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
from router_tiers import router as tiers_router
from router_users import router as users_router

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


def _seed_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Admin user
        if not db.query(models.User).first():
            admin = models.User(
                email="admin@syscora.com",
                full_name="Administrateur Syscora",
                hashed_password=hash_password("Admin@2024"),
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

        # Paramètre plan actif — seeding idempotent
        if not db.query(models.GlobalSetting).filter(models.GlobalSetting.key == "plan_comptable").first():
            db.add(models.GlobalSetting(key="plan_comptable", value=models.PlanComptable.PCG))
            db.flush()

        # Plan Comptable Général (PCG) — seeding idempotent
        if not db.query(models.ClasseComptable).filter(
            models.ClasseComptable.chart_of_accounts == models.PlanComptable.PCG
        ).first():
            _seed_pcg(db)

        # Plan Comptable SYSCOHADA — seeding idempotent
        if not db.query(models.ClasseComptable).filter(
            models.ClasseComptable.chart_of_accounts == models.PlanComptable.SYSCOHADA
        ).first():
            _seed_syscohada(db)

        # Journaux comptables — seeding idempotent
        if not db.query(models.Journal).first():
            _seed_journaux(db)

        # Taux TVA — seeding idempotent
        if not db.query(models.TauxTVA).first():
            _seed_tva(db)

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _seed_pcg(db):
    """Seed le Plan Comptable Général français (PCG 2005, classes 1–7)."""
    classes = [
        (1, "Comptes de capitaux"),
        (2, "Comptes d'immobilisations"),
        (3, "Comptes de stocks et en-cours"),
        (4, "Comptes de tiers"),
        (5, "Comptes financiers"),
        (6, "Comptes de charges"),
        (7, "Comptes de produits"),
    ]
    classe_objs = {}
    for num, lib in classes:
        c = models.ClasseComptable(numero=num, libelle=lib, chart_of_accounts=models.PlanComptable.PCG)
        db.add(c)
        classe_objs[num] = c
    db.flush()

    comptes_pcg = [
        # Classe 1 — Capitaux
        ("101000", "Capital social", models.TypeCompteGeneral.PASSIF, 1),
        ("106000", "Réserves", models.TypeCompteGeneral.PASSIF, 1),
        ("120000", "Résultat de l'exercice (bénéfice)", models.TypeCompteGeneral.PASSIF, 1),
        ("129000", "Résultat de l'exercice (perte)", models.TypeCompteGeneral.ACTIF, 1),
        ("164000", "Emprunts auprès des établissements de crédit", models.TypeCompteGeneral.PASSIF, 1),
        # Classe 2 — Immobilisations
        ("211000", "Terrains", models.TypeCompteGeneral.ACTIF, 2),
        ("213000", "Constructions", models.TypeCompteGeneral.ACTIF, 2),
        ("215000", "Installations techniques, matériel", models.TypeCompteGeneral.ACTIF, 2),
        ("218000", "Autres immobilisations corporelles", models.TypeCompteGeneral.ACTIF, 2),
        ("280000", "Amortissements des immobilisations", models.TypeCompteGeneral.ACTIF, 2),
        # Classe 3 — Stocks
        ("310000", "Matières premières", models.TypeCompteGeneral.ACTIF, 3),
        ("355000", "Produits finis", models.TypeCompteGeneral.ACTIF, 3),
        # Classe 4 — Tiers
        ("401000", "Fournisseurs", models.TypeCompteGeneral.PASSIF, 4),
        ("404000", "Fournisseurs d'immobilisations", models.TypeCompteGeneral.PASSIF, 4),
        ("411000", "Clients", models.TypeCompteGeneral.ACTIF, 4),
        ("421000", "Personnel — rémunérations dues", models.TypeCompteGeneral.PASSIF, 4),
        ("431000", "Sécurité sociale", models.TypeCompteGeneral.PASSIF, 4),
        ("441000", "État — subventions à recevoir", models.TypeCompteGeneral.ACTIF, 4),
        ("445700", "TVA collectée", models.TypeCompteGeneral.PASSIF, 4),
        ("445660", "TVA déductible sur achats", models.TypeCompteGeneral.ACTIF, 4),
        ("455000", "Associés — comptes courants", models.TypeCompteGeneral.PASSIF, 4),
        # Classe 5 — Finances
        ("512000", "Banques — comptes en euros", models.TypeCompteGeneral.ACTIF, 5),
        ("530000", "Caisse", models.TypeCompteGeneral.ACTIF, 5),
        # Classe 6 — Charges
        ("601000", "Achats de matières premières", models.TypeCompteGeneral.CHARGE, 6),
        ("602000", "Achats de fournitures", models.TypeCompteGeneral.CHARGE, 6),
        ("604000", "Achats d'études et prestations de services", models.TypeCompteGeneral.CHARGE, 6),
        ("606000", "Achats non stockés de matières et fournitures", models.TypeCompteGeneral.CHARGE, 6),
        ("607000", "Achats de marchandises", models.TypeCompteGeneral.CHARGE, 6),
        ("611000", "Sous-traitance générale", models.TypeCompteGeneral.CHARGE, 6),
        ("613000", "Locations", models.TypeCompteGeneral.CHARGE, 6),
        ("616000", "Primes d'assurance", models.TypeCompteGeneral.CHARGE, 6),
        ("621000", "Personnel extérieur à l'entreprise", models.TypeCompteGeneral.CHARGE, 6),
        ("622000", "Rémunérations d'intermédiaires et honoraires", models.TypeCompteGeneral.CHARGE, 6),
        ("623000", "Publicité, publications, relations publiques", models.TypeCompteGeneral.CHARGE, 6),
        ("624000", "Transports de biens et transports collectifs", models.TypeCompteGeneral.CHARGE, 6),
        ("625000", "Déplacements, missions et réceptions", models.TypeCompteGeneral.CHARGE, 6),
        ("626000", "Frais postaux et de télécommunications", models.TypeCompteGeneral.CHARGE, 6),
        ("627000", "Services bancaires et assimilés", models.TypeCompteGeneral.CHARGE, 6),
        ("641000", "Rémunérations du personnel", models.TypeCompteGeneral.CHARGE, 6),
        ("645000", "Charges de sécurité sociale et de prévoyance", models.TypeCompteGeneral.CHARGE, 6),
        ("671000", "Charges exceptionnelles sur opérations de gestion", models.TypeCompteGeneral.CHARGE, 6),
        ("681000", "Dotations aux amortissements", models.TypeCompteGeneral.CHARGE, 6),
        # Classe 7 — Produits
        ("701000", "Ventes de produits finis", models.TypeCompteGeneral.PRODUIT, 7),
        ("706000", "Prestations de services", models.TypeCompteGeneral.PRODUIT, 7),
        ("707000", "Ventes de marchandises", models.TypeCompteGeneral.PRODUIT, 7),
        ("708000", "Produits des activités annexes", models.TypeCompteGeneral.PRODUIT, 7),
        ("740000", "Subventions d'exploitation", models.TypeCompteGeneral.PRODUIT, 7),
        ("754000", "Ristournes et rabais obtenus", models.TypeCompteGeneral.PRODUIT, 7),
        ("771000", "Produits exceptionnels sur opérations de gestion", models.TypeCompteGeneral.PRODUIT, 7),
        ("781000", "Reprises sur amortissements", models.TypeCompteGeneral.PRODUIT, 7),
    ]

    for numero, libelle, type_cg, classe_num in comptes_pcg:
        cg = models.CompteGeneral(
            numero=numero,
            libelle=libelle,
            type=type_cg,
            classe_id=classe_objs[classe_num].id,
            chart_of_accounts=models.PlanComptable.PCG,
        )
        db.add(cg)
    db.flush()


def _seed_syscohada(db):
    """Seed le Plan Comptable SYSCOHADA (révisé 2017, classes 1–8)."""
    classes = [
        (1, "Comptes de ressources durables"),
        (2, "Comptes d'actif immobilisé"),
        (3, "Comptes de stocks"),
        (4, "Comptes de tiers"),
        (5, "Comptes de trésorerie"),
        (6, "Comptes de charges des activités ordinaires"),
        (7, "Comptes de produits des activités ordinaires"),
        (8, "Autres charges et autres produits"),
    ]
    classe_objs = {}
    for num, lib in classes:
        c = models.ClasseComptable(numero=num, libelle=lib, chart_of_accounts=models.PlanComptable.SYSCOHADA)
        db.add(c)
        classe_objs[num] = c
    db.flush()

    comptes_syscohada = [
        # Classe 1 — Ressources durables
        ("101", "Capital social", models.TypeCompteGeneral.PASSIF, 1),
        ("104", "Primes liées au capital social", models.TypeCompteGeneral.PASSIF, 1),
        ("111", "Réserve légale", models.TypeCompteGeneral.PASSIF, 1),
        ("129", "Report à nouveau (solde débiteur)", models.TypeCompteGeneral.ACTIF, 1),
        ("161", "Emprunts et dettes financières", models.TypeCompteGeneral.PASSIF, 1),
        ("18",  "Dettes de financement", models.TypeCompteGeneral.PASSIF, 1),
        # Classe 2 — Actif immobilisé
        ("211", "Terrains", models.TypeCompteGeneral.ACTIF, 2),
        ("212", "Agencements et aménagements de terrains", models.TypeCompteGeneral.ACTIF, 2),
        ("213", "Bâtiments", models.TypeCompteGeneral.ACTIF, 2),
        ("231", "Matériel et outillages industriels", models.TypeCompteGeneral.ACTIF, 2),
        ("232", "Matériel de transport", models.TypeCompteGeneral.ACTIF, 2),
        ("234", "Matériel et mobilier de bureau", models.TypeCompteGeneral.ACTIF, 2),
        ("244", "Matériel informatique", models.TypeCompteGeneral.ACTIF, 2),
        ("28",  "Amortissements", models.TypeCompteGeneral.ACTIF, 2),
        # Classe 3 — Stocks
        ("31",  "Marchandises", models.TypeCompteGeneral.ACTIF, 3),
        ("32",  "Matières premières et fournitures liées", models.TypeCompteGeneral.ACTIF, 3),
        ("35",  "Produits finis", models.TypeCompteGeneral.ACTIF, 3),
        ("37",  "En-cours", models.TypeCompteGeneral.ACTIF, 3),
        # Classe 4 — Tiers
        ("401", "Fournisseurs d'exploitation", models.TypeCompteGeneral.PASSIF, 4),
        ("402", "Fournisseurs d'immobilisations", models.TypeCompteGeneral.PASSIF, 4),
        ("411", "Clients", models.TypeCompteGeneral.ACTIF, 4),
        ("412", "Clients effets à recevoir", models.TypeCompteGeneral.ACTIF, 4),
        ("421", "Personnel — rémunérations dues", models.TypeCompteGeneral.PASSIF, 4),
        ("431", "Organismes sociaux — cotisations", models.TypeCompteGeneral.PASSIF, 4),
        ("441", "État — impôts et taxes à payer", models.TypeCompteGeneral.PASSIF, 4),
        ("4431","TVA facturée (collectée)", models.TypeCompteGeneral.PASSIF, 4),
        ("4451","TVA récupérable sur achats", models.TypeCompteGeneral.ACTIF, 4),
        ("471", "Débiteurs divers", models.TypeCompteGeneral.ACTIF, 4),
        ("472", "Créditeurs divers", models.TypeCompteGeneral.PASSIF, 4),
        # Classe 5 — Trésorerie
        ("521", "Banques", models.TypeCompteGeneral.ACTIF, 5),
        ("531", "Caisse siège social", models.TypeCompteGeneral.ACTIF, 5),
        ("551", "Dépôts et cautionnements", models.TypeCompteGeneral.ACTIF, 5),
        # Classe 6 — Charges
        ("601", "Achats de marchandises", models.TypeCompteGeneral.CHARGE, 6),
        ("602", "Achats de matières premières", models.TypeCompteGeneral.CHARGE, 6),
        ("604", "Achats stockés autres approvisionnements", models.TypeCompteGeneral.CHARGE, 6),
        ("605", "Autres achats", models.TypeCompteGeneral.CHARGE, 6),
        ("611", "Transports sur achats", models.TypeCompteGeneral.CHARGE, 6),
        ("621", "Sous-traitance générale", models.TypeCompteGeneral.CHARGE, 6),
        ("622", "Locations et charges locatives", models.TypeCompteGeneral.CHARGE, 6),
        ("623", "Redevances de crédit-bail", models.TypeCompteGeneral.CHARGE, 6),
        ("624", "Entretien, réparations et maintenance", models.TypeCompteGeneral.CHARGE, 6),
        ("625", "Primes d'assurance", models.TypeCompteGeneral.CHARGE, 6),
        ("626", "Études, recherches et documentation", models.TypeCompteGeneral.CHARGE, 6),
        ("627", "Publicité, publications, relations publiques", models.TypeCompteGeneral.CHARGE, 6),
        ("628", "Frais de télécommunications", models.TypeCompteGeneral.CHARGE, 6),
        ("631", "Frais bancaires", models.TypeCompteGeneral.CHARGE, 6),
        ("641", "Impôts et taxes directs", models.TypeCompteGeneral.CHARGE, 6),
        ("642", "Taxes sur chiffre d'affaires — non récupérables", models.TypeCompteGeneral.CHARGE, 6),
        ("661", "Rémunérations directes versées au personnel", models.TypeCompteGeneral.CHARGE, 6),
        ("663", "Indemnités forfaitaires versées au personnel", models.TypeCompteGeneral.CHARGE, 6),
        ("664", "Charges sociales", models.TypeCompteGeneral.CHARGE, 6),
        ("681", "Dotations aux amortissements", models.TypeCompteGeneral.CHARGE, 6),
        ("697", "Impôt sur le résultat", models.TypeCompteGeneral.CHARGE, 6),
        # Classe 7 — Produits
        ("701", "Ventes de marchandises", models.TypeCompteGeneral.PRODUIT, 7),
        ("702", "Ventes de produits finis", models.TypeCompteGeneral.PRODUIT, 7),
        ("703", "Ventes de produits en cours", models.TypeCompteGeneral.PRODUIT, 7),
        ("705", "Travaux facturés", models.TypeCompteGeneral.PRODUIT, 7),
        ("706", "Services vendus", models.TypeCompteGeneral.PRODUIT, 7),
        ("707", "Produits accessoires", models.TypeCompteGeneral.PRODUIT, 7),
        ("741", "Subventions d'exploitation reçues", models.TypeCompteGeneral.PRODUIT, 7),
        ("754", "Ristournes et rabais obtenus", models.TypeCompteGeneral.PRODUIT, 7),
        ("771", "Revenus des créances et valeurs mobilières", models.TypeCompteGeneral.PRODUIT, 7),
        ("781", "Reprises de provisions", models.TypeCompteGeneral.PRODUIT, 7),
        # Classe 8 — Autres charges / produits
        ("81",  "Valeurs comptables des cessions d'immobilisations", models.TypeCompteGeneral.CHARGE, 8),
        ("82",  "Produits des cessions d'immobilisations", models.TypeCompteGeneral.PRODUIT, 8),
        ("83",  "Charges hors activités ordinaires", models.TypeCompteGeneral.CHARGE, 8),
        ("84",  "Produits hors activités ordinaires", models.TypeCompteGeneral.PRODUIT, 8),
        ("89",  "Impôt sur le résultat hors activités ordinaires", models.TypeCompteGeneral.CHARGE, 8),
    ]

    for numero, libelle, type_cg, classe_num in comptes_syscohada:
        cg = models.CompteGeneral(
            numero=numero,
            libelle=libelle,
            type=type_cg,
            classe_id=classe_objs[classe_num].id,
            chart_of_accounts=models.PlanComptable.SYSCOHADA,
        )
        db.add(cg)
    db.flush()


def _seed_journaux(db):
    journaux = [
        ("ACH", "Journal des Achats", models.TypeJournal.ACHATS),
        ("VTE", "Journal des Ventes", models.TypeJournal.VENTES),
        ("BNQ", "Journal de Banque", models.TypeJournal.BANQUE),
        ("CAI", "Journal de Caisse", models.TypeJournal.CAISSE),
        ("OD", "Journal des Opérations Diverses", models.TypeJournal.OPERATIONS_DIVERSES),
    ]
    for code, libelle, typ in journaux:
        db.add(models.Journal(code=code, libelle=libelle, type=typ))
    db.flush()


def _seed_tva(db):
    taux = [
        (0.0, "Exonéré / Hors TVA"),
        (5.5, "TVA 5.5% — Taux réduit"),
        (10.0, "TVA 10% — Taux intermédiaire"),
        (20.0, "TVA 20% — Taux normal"),
    ]
    for taux_val, libelle in taux:
        db.add(models.TauxTVA(taux=taux_val, libelle=libelle))
    db.flush()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _seed_db()
    yield


app = FastAPI(
    title="Syscora API",
    description="API de comptabilité analytique Syscora",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    error_code = _HTTP_ERROR_CODES.get(exc.status_code, "HTTP_ERROR")
    body = schemas.ErrorResponse(
        message=str(exc.detail),
        error=schemas.ErrorDetail(code=error_code, detail=f"HTTP {exc.status_code}"),
        trace_id=str(uuid.uuid4()),
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=body.model_dump(),
        headers=dict(exc.headers) if exc.headers else None,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    first = errors[0] if errors else {}
    field = " → ".join(str(loc) for loc in first.get("loc", []))
    msg = first.get("msg", "Données invalides")
    human_msg = f"Champ '{field}' : {msg}" if field else msg
    body = schemas.ErrorResponse(
        message=human_msg,
        error=schemas.ErrorDetail(code="VALIDATION_ERROR", detail=str(errors)),
        trace_id=str(uuid.uuid4()),
    )
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content=body.model_dump())


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    trace = str(uuid.uuid4())
    body = schemas.ErrorResponse(
        message="Une erreur interne est survenue. Veuillez réessayer ou contacter le support.",
        error=schemas.ErrorDetail(code="INTERNAL_SERVER_ERROR", detail=str(exc)),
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
