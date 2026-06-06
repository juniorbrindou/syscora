# TICKET-081 — Refactor database.py : engine factory par tenant + pool de connexions

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Base de données |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-078 |

## Contexte

`backend/database.py` actuel crée un seul engine global depuis `DATABASE_URL`. Avec le multi-tenant, chaque tenant a sa propre URL de connexion. Il faut un pool d'engines dynamique, géré par `TenantRegistry`, sans casser la dépendance `Depends(get_db)` utilisée dans tous les routers.

## Objectif

Refactoriser `database.py` pour que `get_db()` retourne une session vers la DB du tenant courant (résolu depuis `request.state.tenant_slug`). Garder la compatibilité du pattern `Depends(get_db)` existant.

## Critères d'acceptation

- [ ] `get_db(request: Request)` résout `tenant_slug` depuis `request.state` → `TenantRegistry.get_session_factory(slug)` → session
- [ ] Fallback : si `tenant_slug` absent (routes CLI ou tests), utilise `DATABASE_URL` env (compat mono-tenant)
- [ ] Pool d'engines configurables via env : `TENANT_DB_POOL_SIZE` (défaut 5), `TENANT_DB_MAX_OVERFLOW` (défaut 10)
- [ ] `close_all_engines()` appelé au shutdown de l'app (lifespan) pour libérer les connexions proprement
- [ ] `Base` ORM reste inchangé (toutes les 34 tables continuent d'hériter de `Base`)
- [ ] `engine` et `SessionLocal` globaux supprimés de `database.py` (plus mono-tenant)
- [ ] Tests avec deux tenants : requêtes simultanées → sessions isolées, pas de cross-contamination
- [ ] Benchmark : overhead < 2ms par résolution (cache chaud)

## Definition of Done

- Tous les routers fonctionnent sans modification (seul `database.py` change)
- Tests de régression complets passent
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/database.py` (refactorisé complet)
- `backend/main.py` (lifespan : `close_all_engines()` au shutdown)
- `backend/tenant_registry.py` (intégration pool)
- `backend/.env.example` (ajout variables pool)
