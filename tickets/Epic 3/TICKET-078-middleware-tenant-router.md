# TICKET-078 — Middleware TenantRouter : résolution tenant sur chaque requête

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 1 — Fondation tenant |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Middleware |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-077 |

## Contexte

Avec le `tenant_slug` présent dans le JWT, chaque requête doit automatiquement résoudre le tenant et injecter la session DB correspondante. Le middleware centralise cette logique pour éviter de la dupliquer dans chaque router. Les routes publiques (login, health, superadmin) bypasse ce middleware.

## Objectif

Créer `backend/tenant_middleware.py` (middleware Starlette) et refactoriser `backend/database.py` pour que `get_db()` soit tenant-aware via l'injection FastAPI.

## Critères d'acceptation

- [ ] `TenantMiddleware` (BaseHTTPMiddleware) :
  - Extrait `tenant_slug` du JWT (cookie ou Authorization header)
  - Stocke dans `request.state.tenant_slug`
  - Routes exclues : `/api/auth/login`, `/api/auth/register`, `/api/superadmin/*`, `/health`, `/docs`, `/openapi.json`
  - Si JWT absent ou invalide sur route protégée → laisse passer (géré par `get_current_user`)
  - Si `tenant_slug` présent mais tenant suspendu → 403 TENANT_SUSPENDED
- [ ] `backend/database.py` refactorisé :
  - `get_db(request: Request)` résout `request.state.tenant_slug` → engine via `TenantRegistry`
  - Fallback sur `DATABASE_URL` env si tenant_slug absent (compat dev mono-tenant)
- [ ] Enregistrement du middleware dans `main.py` (après CSRF, avant routes)
- [ ] `request.state.tenant_slug` accessible dans tous les routers via dépendance `get_tenant_slug(request)`
- [ ] Logs : chaque requête loggée avec `tenant_slug` (extension du middleware logging existant)
- [ ] Tests : requête avec JWT valide → bonne DB ; requête tenant suspendu → 403

## Definition of Done

- Middleware opérationnel, toutes les routes protégées routées correctement
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/tenant_middleware.py` (nouveau)
- `backend/database.py` (refactorisé)
- `backend/main.py` (enregistrement middleware)
- `backend/tests/test_tenant_middleware.py` (nouveau)
