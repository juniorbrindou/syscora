# Syscora

Plateforme de comptabilité (générale + analytique) avec backend FastAPI et frontend Angular.

## Stack actuelle (v3.0.0)

- Backend : FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 15
- Frontend : Angular 21 (standalone), Vitest, Playwright E2E
- Auth : JWT multi-tenant (cookies HTTP-only + claim `tenant` dans le payload)
- Multi-tenant : master DB + une DB PostgreSQL par tenant, fichiers isolés par slug
- Outillage : Docker Compose, pytest, Redis (rate limit prod), Prometheus, GitHub Actions

## Structure du dépôt

```text
syscora/
├── backend/            # API FastAPI, master DB, tenant registry, CLI admin, tests pytest
├── frontend/           # Application Angular (login multi-société, SuperAdmin)
├── tickets/            # Backlog et tickets archivés par Epic (001–101)
├── Docs/               # Runbook multi-tenant, guide migration v2→v3
├── docker-compose.yml  # Orchestration locale api/web/db
├── CLAUDE.md           # Contexte technique pour les agents
├── AGENTS.md           # Instructions agent Cursor
└── README.md           # Ce fichier
```

## Démarrage local

### Option 1 - script rapide

```powershell
./start-dev.ps1
```

### Option 2 - manuel

```bash
# Backend
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8501 --reload

# Frontend
cd frontend
npm ci
npm start
```

### Option 3 - Docker Compose

Copiez `.env.example` vers `.env` et définissez des secrets forts (`POSTGRES_PASSWORD`, `SECRET_KEY`, `ADMIN_INITIAL_PASSWORD` en production).

```bash
docker-compose up -d --build
```

> **Dev local Angular** : `frontend/proxy.conf.json` sert uniquement au `ng serve` local (proxy `/api` → backend). En production, nginx reverse-proxy les appels API.

## Configuration sécurité

| Variable | Description |
|---|---|
| `ENV` | `development` ou `production` (désactive OpenAPI, masque erreurs 500) |
| `CORS_ORIGINS` | Origines autorisées (virgules), jamais `*` avec cookies |
| `ALLOWED_HOSTS` | Hôtes TrustedHost en production |
| `ADMIN_INITIAL_PASSWORD` | Mot de passe admin initial **obligatoire** en prod au premier boot |
| `MASTER_DATABASE_URL` | Base registre des tenants (`syscora_master`) |
| `TENANTS_FILES_ROOT` | Racine des fichiers par tenant (PDF, exports, uploads, backups) |
| `SUPERADMIN_EMAIL` / `SUPERADMIN_INITIAL_PASSWORD` | Compte opérateur plateforme |
| `EXPOSE_ERROR_DETAILS` | `true` pour détails 422/500 en dev uniquement |

Voir `.env.example` pour la liste complète.

### Multi-tenant (v3)

- Architecture : `tickets/Epic 3/ARCHITECTURE-MULTITENANT.md`
- Runbook ops : `Docs/RUNBOOK-MULTITENANT.md`
- Migration v2→v3 : `Docs/migration-v2-to-v3.md`
- CLI : `cd backend && python cli_admin.py tenant-list`

## Qualité et CI

- Tests backend : `cd backend && pytest`
- Tests unitaires frontend : `cd frontend && npm run test:ci`
- Tests E2E (Playwright) : `cd frontend && npm run e2e` — démarre API (SQLite) + `ng serve` automatiquement ; admin E2E : `admin@syscora.com` / `Admin@2024` via `ADMIN_INITIAL_PASSWORD`
- Build frontend : `cd frontend && npm run build`
- CI GitHub Actions : pytest + `npm test` + build + job Playwright E2E

## État projet

| Epic | Version | Statut |
|---|---|---|
| **Epic 1 — MVP comptabilité** | **v1.0.0** | ✅ Livré (001–041 · `tickets/Epic 1/`) |
| **Epic 2 — Complétion post-MVP** | **v2.0.0** | ✅ Livré (042–073 · `tickets/Epic 2/`) |
| **Epic 3 — Multi-tenant & prod** | **v3.0.0** | ✅ Livré (074–101 · `tickets/Epic 3/`) |

**101 tickets livrés** — backlog actif vide. Prochaine étape : définir **Epic 4** (voir `PRD.md` Phase 2 : multi-devises, dashboards KPI, SSO, …).

| Epic | Contenu principal |
|---|---|
| Epic 1 | Comptabilité GL/analytique, auth, frontend, CI, plans PCG/SYSCOHADA |
| Epic 2 | UI complémentaires, matrice audit, admin PCG, E2E, durcissement sécurité |
| Epic 3 | Multi-tenant (DB par client), SuperAdmin, rate limit Redis, backup, observabilité |

Suivi détaillé : `tickets/STATUS.md` · roadmap : `tickets/PHASES.md`
