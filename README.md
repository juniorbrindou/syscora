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

```bash
docker-compose up -d --build
```

## Qualité et CI

- Tests backend : `cd backend && pytest`
- Build frontend : `cd frontend && npm run build`
- CI GitHub Actions : workflow `backend` (pytest) + `frontend` (build)

## État roadmap

- Phase 2 backend : terminée (archivée dans `tickets/DAM/`)
- Phase 3 frontend : en cours (tickets 014 à 024)
- Phase 4 qualité/ops : en cours (tests, CI, logs)
- Phase 5 plans comptables : démarrée (tickets 031+)

Voir `tickets/PHASES.md` et `tickets/STATUS.md` pour le suivi détaillé.
