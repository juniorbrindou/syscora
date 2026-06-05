# TICKET-076 — TenantRegistry service : résolution slug → DB URL + cache

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 1 — Fondation tenant |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Services |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-075 |

## Contexte

Chaque requête API doit être routée vers la bonne base de données tenant. La résolution `slug → DB URL` doit être rapide (cache in-memory ou Redis) pour ne pas ajouter de latence sur chaque appel. Le service doit aussi gérer le cycle de vie des connexions (pool par tenant, invalidation de cache si tenant suspendu).

## Objectif

Créer `backend/tenant_registry.py` : service de résolution et gestion des connexions tenant. Ce service est la pièce centrale de l'isolation multi-tenant.

## Critères d'acceptation

- [ ] `TenantRegistry` singleton avec :
  - `get_tenant(slug: str) → Tenant` : charge depuis master DB, lève 404 si inexistant ou suspendu
  - `get_engine(slug: str) → Engine` : retourne l'engine SQLAlchemy du tenant (créé si absent du pool)
  - `get_session_factory(slug: str) → sessionmaker` : factory de sessions pour le tenant
  - `invalidate(slug: str)` : supprime le cache/engine d'un tenant (utile après suspension)
  - `create_tenant(name, plan, admin_email, admin_password) → Tenant` : crée DB, slug, initialise schéma + seed
- [ ] Cache in-memory des engines (dict `slug → Engine`) avec pool_size configurable
- [ ] Chaque engine créé avec `pool_pre_ping=True`, `pool_size=5`, `max_overflow=10`
- [ ] Log structuré à chaque résolution (slug, cache_hit, duration_ms)
- [ ] Validation du statut tenant : `active` uniquement pour les requêtes métier
- [ ] Tests unitaires : résolution correcte, invalidation, tenant suspendu lève 403

## Definition of Done

- Service opérationnel avec cache
- Tests passent (`pytest backend/tests/test_tenant_registry.py`)
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/tenant_registry.py` (nouveau)
- `backend/tests/test_tenant_registry.py` (nouveau)
