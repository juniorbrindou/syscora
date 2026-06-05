# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Stack

**Backend:** FastAPI + SQLAlchemy 2.0 + PostgreSQL 15 + JWT (HTTP-only cookies)  
**Frontend:** Angular 21 (standalone components, no NgModules) + RxJS + Vitest  
**Infra:** Docker Compose (api:8000, web:4200, db:5432)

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

### Flux de données

```
Angular (4200) → /api proxy → FastAPI (8000) → PostgreSQL
```

Le fichier `frontend/proxy.conf.json` route toutes les requêtes `/api` vers le backend. Les tokens JWT sont stockés dans des cookies HTTP-only (jamais en localStorage).

### Backend

| Fichier | Rôle |
|---|---|
| `main.py` | Point d'entrée : lifespan (seeding BDD), handlers d'erreurs globaux, enregistrement des routers |
| `models.py` | ORM SQLAlchemy : User, CompteAnalytique, AxeAnalytique, EcritureAnalytique, BlacklistedToken |
| `schemas.py` | Modèles Pydantic : `ApiResponse[T]`, `PaginatedResponse[T]` + DTOs par entité |
| `auth.py` | Hachage bcrypt, création/validation JWT, rate limiting, dépendance `get_current_user` |
| `database.py` | Session SQLAlchemy, chargement `DATABASE_URL` depuis `.env` |
| `router_*.py` | Un router par domaine : auth, comptes, axes, ecritures, dashboard, menu, users |

Toutes les routes API sont préfixées `/api`. Le seeding automatique au démarrage crée un admin + des données de démo (comptes 601000–706000, axes CC-IT/CC-MKT/PRJ-ALPHA).

Les références d'écritures sont auto-générées au format `ECR-YYYYMMDD-NNNNN`.

### Frontend

| Fichier | Rôle |
|---|---|
| `app.routes.ts` | Routes avec lazy loading + `authGuard` / `adminGuard` |
| `services/api.service.ts` | Tous les appels HTTP (source unique) |
| `services/auth.service.ts` | État d'authentification (BehaviorSubject) |
| `interceptors/error.interceptor.ts` | Rafraîchissement automatique du token + normalisation des erreurs |
| `layout/shell.ts` | Layout principal avec sidebar |
| `models/index.ts` | Interfaces TypeScript synchronisées avec les réponses API |

Les composants sont tous `standalone: true`. Les routes sont lazy-loadées avec `import(...).then((m) => m.PageComponent)`.

### Modèle de données

- **User** — rôles : `admin`, `comptable`, `manager`
- **CompteAnalytique** — types : `CHARGE`, `PRODUIT`, `NEUTRE`
- **AxeAnalytique** — types : `CENTRE_COUT`, `PROJET`, `DEPARTEMENT`
- **EcritureAnalytique** — liée à un compte + un axe ; `sens` : `DEBIT` / `CREDIT` ; `montant` positif à 2 décimales ; `devise` ISO 3 lettres majuscules

### Réponses API

Toutes les réponses suivent `ApiResponse[T]` (données + statut + message) ou `PaginatedResponse[T]` (+ total + page + size). Les erreurs incluent un `trace_id` et un `error_code` sémantique (BAD_REQUEST, UNAUTHORIZED, VALIDATION_ERROR…).

## Variables d'environnement

Fichier `.env` à la racine du dossier `backend/` :

```env
DATABASE_URL=postgresql://user:password@localhost:5432/syscora
SECRET_KEY=...
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

---

## Projet de référence

Le projet de référence est `D:\NetAppli\framework` (Laravel/Lumen multi-tenant).  
Le module comptabilité se trouve dans `D:\NetAppli\framework\app\Modules\Accounting\`.  
On s'en inspire fonctionnellement, mais on adapte à FastAPI + PostgreSQL + Angular 21.

---

## Roadmap d'implémentation

### Phase 1 — Core & Auth
- En cours de finalisation (tickets 011 à 013)
- Focus : migration auth, email verification, stabilisation E2E frontend auth

### Phase 2 — Module Comptabilité Backend
- Terminée (archivée dans `tickets/Epic 1/`)
- Livrables backend principaux en place : PCG, grand livre, tiers, facturation, analytique, budget, trésorerie, périodes, rapports

### Phase 3 — Frontend Angular
- En cours (tickets 014 à 024)
- Focus : brancher les écrans UI sur les APIs backend déjà livrées

### Phase 4 — Infrastructure & Qualité
- En cours (tickets 025 à 030)
- Focus : tests backend stables, CI GitHub Actions, logs structurés, synchro documentation

### Phase 5 — Plans comptables
- Démarrée (tickets 031 à 036)
- Focus : registre plans PCG/SYSCOHADA, seeders modulaires, règles métier plan-aware

---

## Conventions de code

- **Réponses API :** toujours `ApiResponse[T]` ou `PaginatedResponse[T]`
- **Erreurs :** lever `HTTPException` (jamais `return {"success": false}`)
- **Angular :** composants `standalone: true`, routes lazy-loadées
- **Commits :** un commit par feature complète
- **Pas de commentaires** sauf si la logique métier est non-évidente
