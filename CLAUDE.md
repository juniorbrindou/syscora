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

### Phase 1 — Core (corrections + améliorations)
- [ ] Corriger `router_users.py` (modifié non commité)
- [ ] Password reset + email verification (`email_service.py` à compléter)
- [ ] RBAC fins : permissions par fonctionnalité (pas juste le rôle)
- [ ] Profile management : `PUT /api/me`
- [ ] Audit log : qui a fait quoi, quand

### Phase 2 — Module Comptabilité (Backend)

#### 2a. Plan comptable général (PCG)
- [ ] Modèles : `ClasseComptable`, `CompteGeneral`, `TauxTVA`
- [ ] CRUD routes + seeding du PCG français standard

#### 2b. Grand livre (double-entry bookkeeping)
- [ ] Modèles : `Journal`, `EcritureGrandLivre`, `LigneEcriture`
- [ ] Validation : total débits == total crédits (contrainte métier)
- [ ] Auto-génération de la référence d'écriture

#### 2c. Tiers (clients & fournisseurs)
- [ ] Modèle `Tiers` (type: CLIENT / FOURNISSEUR / LES_DEUX)
- [ ] Liaison avec factures et écritures

#### 2d. Facturation
- [ ] Modèles : `Facture`, `LigneFacture`
- [ ] Génération automatique d'écritures depuis une facture
- [ ] Export PDF (WeasyPrint ou ReportLab)

#### 2e. Analytique avancée
- [ ] `SectionAnalytique` (sous-axes)
- [ ] `RepartitionAnalytique` (ventilation % sur N axes)

#### 2f. Budget
- [ ] Modèles : `Budget`, `LigneBudget`, `RevisionBudget`
- [ ] Service comparaison budget vs réalisé

#### 2g. Trésorerie & rapprochement bancaire
- [ ] Modèles : `CompteBancaire`, `TransactionBancaire`
- [ ] Import : CSV, OFX, MT940
- [ ] Rapprochement automatique

#### 2h. Période comptable
- [ ] Modèle `PeriodeComptable`
- [ ] Clôture de période (verrouillage des écritures)

#### 2i. Rapports comptables
- [ ] Balance des comptes
- [ ] Grand livre détaillé
- [ ] Compte de résultat
- [ ] Bilan simplifié
- [ ] Export FEC (norme DGFiP)

### Phase 3 — Frontend Angular
- [ ] Dashboard : graphiques ECharts, KPIs dynamiques
- [ ] Plan comptable : arborescence classes/comptes
- [ ] Saisie d'écritures multi-lignes (débit/crédit)
- [ ] Gestion des tiers
- [ ] Facturation (liste, création, aperçu PDF)
- [ ] Budget (budget vs réalisé)
- [ ] Import bancaire (upload + matching UI)
- [ ] Rapports (affichage + export)
- [ ] Mode sombre + responsive mobile

### Phase 4 — Infrastructure & Qualité
- [ ] Tests backend avec pytest
- [ ] Alembic pour migrations versionnées
- [ ] CI/CD GitHub Actions
- [ ] Logs structurés + monitoring

---

## Conventions de code

- **Réponses API :** toujours `ApiResponse[T]` ou `PaginatedResponse[T]`
- **Erreurs :** lever `HTTPException` (jamais `return {"success": false}`)
- **Angular :** composants `standalone: true`, routes lazy-loadées
- **Commits :** un commit par feature complète
- **Pas de commentaires** sauf si la logique métier est non-évidente
