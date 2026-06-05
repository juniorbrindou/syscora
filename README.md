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
