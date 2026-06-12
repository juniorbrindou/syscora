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

| Epic | Version | Statut |
|---|---|---|
| **Epic 1 — MVP comptabilité** | v1.0.0 | ✅ Livré (001–041) |
| **Epic 2 — Complétion post-MVP** | v2.0.0 | ✅ Livré (042–073) |
| **Epic 3 — Entreprise & montée en charge** | v3.0.0 | ✅ Livré (074–101) |
| **Epic 4 — Répartition analytique automatique** | v4.0.0 | ✅ Livré (102–115) |
| **Epic 5 — Reporting analytique & Clôture d'exercice** | v5.0.0 | ✅ Livré (117–138) |
| **Epic 6 — Sécurité, Qualité & Infrastructure** | v6.0.0 | ✅ Livré (139–155) |
| **Epic 7 — Cycle de vente & facturation électronique** | v7.0.0 | ✅ Livré (156–173) |

Suivi : `tickets/STATUS.md` · ordre : `tickets/PHASES.md` · guide Epic 4 : `Docs/GUIDE-REPARTITION-AUTO.md` · guide Epic 7 : `Docs/GUIDE-CYCLE-VENTE.md`

### Epic 7 — livrables clés

- **Catalogue articles** : modèle `Article`, API `/api/articles`, picker dans les formulaires facture/devis/récurrente
- **Devis** : workflow BROUILLON → ENVOYE → ACCEPTE/REFUSE/EXPIRE (dérivé) → CONVERTI, PDF, conversion atomique en facture
- **Factures récurrentes** : `recurrence_service.py`, 4 périodicités, scheduler APScheduler quotidien + advisory lock PostgreSQL (gunicorn multi-workers), UI pause/reprise/génération manuelle
- **Pièces jointes** : `piece_jointe_service.py`, GED polymorphe (FACTURE, ECRITURE_GL, DEVIS, AVOIR), magic bytes + UUID disque, composant UI partagé `shared/pieces-jointes`
- **Factur-X** : `facturx_service.py` — PDF/A-3 + XML CII EN 16931 (lib `factur-x`), endpoint `/facturx/verifier` de pré-contrôle, champs légaux `tiers.tva_intracom`/`code_pays`
- Migrations : `0013_articles` → `0017_facturx_champs_legaux` · permissions `articles.*`, `devis.*`
- Tests : 59 pytest (`test_articles`, `test_devis`, `test_factures_recurrentes`, `test_pieces_jointes`, `test_facturx`) + 3 specs Playwright

### Epic 4 — livrables clés

- Moteur `repartition_auto_service.py` (FIXE, PROPORTIONNEL_SECTION)
- API `/api/regles-repartition/*` + historique exécutions
- UI `/regles-repartition` (CRUD, simulation, exécution batch)
- Tests pytest + E2E Playwright `repartition-auto.spec.ts`

### Epic 5 — livrables clés

- Clôture d'exercice : `cloture_service.py`, API `/api/exercices/*`, wizard UI `/exercices`
- Rapports analytiques : P&L, balance segmentée, budget vs réel (`/api/rapports/analytique/*`, UI `/rapports-analytiques`)
- Exports Excel/CSV : `export_service.py` (openpyxl) + `ExportButtonComponent` partagé
- Avoirs : `router_avoirs.py` (écriture GL inverse, PDF), UI `/avoirs` + modale depuis `/factures`
- Relances clients : `relance_service.py` (templates 3 niveaux), UI `/relances`
- Tests : `test_epic5_integration.py` + 4 specs E2E Playwright

---

### Epic 6 — livrables clés

- **Sécurité** : validation `SECRET_KEY` en prod, suppression sessionStorage tenant, fix boucle refresh token, PermissionChecker sur routes factures/avoirs/relances
- **Backend** : transactions atomiques (logo+facture+permissions), logs scrubbing, pagination bornée
- **Frontend** : `takeUntilDestroyed` sur tous les composants, `forkJoin` ngOnInit, extraction modales factures
- **Infrastructure** : Docker healthchecks + resource limits + gunicorn 4 workers, Nginx rate limiting + security headers, backup PostgreSQL quotidien

---

## Conventions de code

- **Réponses API :** toujours `ApiResponse[T]` ou `PaginatedResponse[T]`
- **Erreurs :** lever `HTTPException` (jamais `return {"success": false}`)
- **Angular :** composants `standalone: true`, routes lazy-loadées, `takeUntilDestroyed` sur toutes les subscriptions
- **Commits :** un commit par feature complète
- **Pas de commentaires** sauf si la logique métier est non-évidente
- **Secrets :** jamais de valeur par défaut hardcodée — générer avec `secrets.token_urlsafe(64)`
