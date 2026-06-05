# Syscora

Plateforme de comptabilité (générale + analytique) avec backend FastAPI et frontend Angular.

## Stack actuelle

- Backend : FastAPI, SQLAlchemy, Alembic, PostgreSQL
- Frontend : Angular standalone
- Auth : JWT (Bearer/cookie HTTP-only côté API)
- Outillage : Docker Compose, pytest, GitHub Actions

## Structure du dépôt

```text
syscora/
├── backend/            # API FastAPI, modèles SQLAlchemy, migrations Alembic, tests pytest
├── frontend/           # Application Angular
├── tickets/            # Backlog, roadmap et tickets par phase
├── docker-compose.yml  # Orchestration locale api/web/db
├── CLAUDE.md           # Contexte technique du projet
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
| `EXPOSE_ERROR_DETAILS` | `true` pour détails 422/500 en dev uniquement |

Voir `.env.example` pour la liste complète.

## Qualité et CI

- Tests backend : `cd backend && pytest`
- Tests unitaires frontend : `cd frontend && npm run test:ci`
- Tests E2E (Playwright) : `cd frontend && npm run e2e` — démarre API (SQLite) + `ng serve` automatiquement ; admin E2E : `admin@syscora.com` / `Admin@2024` via `ADMIN_INITIAL_PASSWORD`
- Build frontend : `cd frontend && npm run build`
- CI GitHub Actions : pytest + `npm test` + build + job Playwright E2E

## État projet

| Epic | Version | Statut |
|---|---|---|
| **Epic 1 — MVP comptabilité** | **v1.0.0** | ✅ Livré (tag `v1.0.0`, tickets 001–041 dans `tickets/Epic 1/`) |
| **Epic 2 — Complétion post-MVP** | v2.0.0 (cible) | 🔄 En cours (tickets 042+ à la racine `tickets/`) |

L'Epic 1 couvre : backend comptable complet, auth, frontend principal, CI pytest, plans PCG/SYSCOHADA.  
L'Epic 2 complète les UI manquantes (paramètres société, lettrage, analytique avancée, admin PCG), la matrice audit et les tests E2E.

### Prochaines priorités Epic 2

1. **Documentation** (042–043) — gouvernance Epic 1 / Epic 2  
2. **Paramètres société** (044–047) — page admin, api.service, menu, PDF ↔ BDD  
3. **Lettrage GL** (048–050) — page, api.service, actions lettrage/délettrage  
4. **Matrice audit** (051–056) — FEC, imports, PCG, enum EXPORT, tests  
5. **Analytique avancée** (057–059) — sections, répartitions, api.service  
6. **Admin PCG** (060–063) — switch plan, CRUD comptes/TVA, arborescence  

Voir `tickets/PHASES.md` et `tickets/STATUS.md` pour le suivi détaillé.
