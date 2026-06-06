# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Stack

**Backend:** FastAPI + SQLAlchemy 2.0 + PostgreSQL 15 + JWT multi-tenant (HTTP-only cookies, claim `tenant`)  
**Frontend:** Angular 21 (standalone components, no NgModules) + RxJS + Vitest + Playwright  
**Infra:** Docker Compose (api:8000, web:4200, db:5432) · Redis rate limit (prod) · Prometheus `/metrics`

## Commands

### Développement local (sans Docker)

```powershell
# Démarrage rapide (backend + frontend)
./start-dev.ps1
```

```bash
# Backend seul (port 8501)
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8501 --reload

# Frontend seul (port 4200)
cd frontend
npm install
npm start
```

### Docker

```bash
docker-compose up -d --build   # démarrage complet
docker-compose down            # arrêt
```

### Frontend

```bash
cd frontend
npm run build    # build production
npm test         # tests Vitest
```

## Architecture

### Flux de données (v3 multi-tenant)

```
Angular (4200) → /api proxy → FastAPI (8000)
                                    │
                    ┌───────────────┴───────────────┐
                    ▼                               ▼
            syscora_master                   syscora_{slug}
         (tenants, superadmins)            (données métier)
                    │
                    └── fichiers : {TENANTS_FILES_ROOT}/{slug}/
```

Le frontend envoie `X-Tenant-ID: <slug>` (intercepteur) après login.  
Les tokens JWT incluent le claim `tenant` (slug). Le middleware résout la DB tenant à chaque requête.

### Backend

| Fichier | Rôle |
|---|---|
| `main.py` | Lifespan, middleware tenant, routers, handlers d'erreurs, métriques |
| `config.py` | CORS allowlist, hosts, flags prod/dev |
| `master_database.py` / `master_models.py` | Session et modèles de la **master DB** (registre tenants) |
| `tenant_registry.py` | Résolution slug → engine SQLAlchemy + cache |
| `tenant_middleware.py` | Injection `request.state.tenant_slug` |
| `database.py` | Factory d'engines par tenant, sessions tenant-aware |
| `tenant_file_service.py` | Chemins fichiers isolés par slug |
| `cli_admin.py` | CLI : create/list/suspend/backup tenants |
| `models.py` / `schemas.py` | ORM métier + DTOs `ApiResponse[T]` |
| `auth.py` / `router_auth.py` | JWT avec `tenant`, login multi-société, switch tenant |
| `router_superadmin.py` | API gestion plateforme |
| `router_*.py` | ~21 routers métier (comptabilité, facturation, GL, …) |
| `scripts/migrate_to_multitenant.py` | Migration v2 mono-tenant → v3 |

Seeding : master DB au démarrage (super-admin) ; données demo par tenant via CLI ou seeders paramétrés.

### Frontend

| Fichier | Rôle |
|---|---|
| `app.routes.ts` | Routes lazy + `authGuard` / guards admin |
| `services/api.service.ts` | Appels HTTP (login avec `tenant_slug`, SuperAdmin, métier) |
| `services/auth.service.ts` | État auth (BehaviorSubject) |
| `services/tenant-store.service.ts` | Tenant courant (sessionStorage) |
| `interceptors/tenant.interceptor.ts` | En-tête `X-Tenant-ID` |
| `interceptors/error.interceptor.ts` | Refresh token + normalisation erreurs |
| `layout/shell.ts` | Shell avec indicateur tenant |

Composants `standalone: true`, routes lazy-loadées.

### Modèle de données (tenant DB)

- **User** — rôles RBAC (`admin`, `comptable`, `manager`) + permissions fines
- **CompteAnalytique** — `CHARGE`, `PRODUIT`, `NEUTRE`
- **AxeAnalytique** — `CENTRE_COUT`, `PROJET`, `DEPARTEMENT`
- **EcritureAnalytique** — compte + axe ; `DEBIT` / `CREDIT` ; devise ISO 4217
- Comptabilité générale : PCG/SYSCOHADA, facturation, lettrage, trésorerie, budgets, périodes, audit

### Réponses API

`ApiResponse[T]` / `PaginatedResponse[T]`. Erreurs avec `trace_id` et codes sémantiques. En production : pas de stack trace client (`EXPOSE_ERROR_DETAILS=false`).

## Variables d'environnement

Fichier `.env` à la racine (Docker) ou `backend/.env` (dev local). Voir `.env.example`.

```env
ENV=development
SECRET_KEY=...

# Tenant par défaut / legacy v2
DATABASE_URL=postgresql://user:password@localhost:5432/syscora

# Registre multi-tenant (obligatoire v3)
MASTER_DATABASE_URL=postgresql://user:password@localhost:5432/syscora_master

TENANTS_FILES_ROOT=./data/tenants
TENANT_DB_POOL_SIZE=5
TENANT_DB_MAX_OVERFLOW=10

SUPERADMIN_EMAIL=superadmin@syscora.local
SUPERADMIN_INITIAL_PASSWORD=...

CORS_ORIGINS=http://localhost:4200
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

---

## Projet de référence

Le projet de référence est `D:\NetAppli\framework` (Laravel/Lumen multi-tenant).  
Le module comptabilité se trouve dans `D:\NetAppli\framework\app\Modules\Accounting\`.  
On s'en inspire fonctionnellement, mais on adapte à FastAPI + PostgreSQL + Angular 21.

---

## Roadmap d'implémentation

| Epic | Version | Statut |
|---|---|---|
| **Epic 1 — MVP comptabilité** | v1.0.0 | ✅ Livré (001–041, tag `v1.0.0`) |
| **Epic 2 — Complétion post-MVP** | v2.0.0 | ✅ Livré (042–073, tag `v2.0.0`) |
| **Epic 3 — Multi-tenant & prod** | v3.0.0 | ✅ Livré (074–101, tag `v3.0.0`) |

Suivi : `tickets/STATUS.md` · ordre et phases : `tickets/PHASES.md`  
Architecture v3 : `tickets/Epic 3/ARCHITECTURE-MULTITENANT.md`  
Ops : `Docs/RUNBOOK-MULTITENANT.md` · migration : `Docs/migration-v2-to-v3.md`

**Backlog actif :** aucun ticket ouvert. Prochain Epic à définir (candidats PRD Phase 2 : multi-devises, dashboards KPI, règles de répartition auto, SSO Keycloak).

---

## Conventions de code

- **Réponses API :** toujours `ApiResponse[T]` ou `PaginatedResponse[T]`
- **Erreurs :** lever `HTTPException` (jamais `return {"success": false}`)
- **Angular :** composants `standalone: true`, routes lazy-loadées
- **Commits :** un commit par feature complète
- **Pas de commentaires** sauf si la logique métier est non-évidente
