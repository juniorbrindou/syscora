# TICKET-085 — Migration DB : initialisation schéma per-tenant via Alembic

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Migrations |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-081 |

## Contexte

Chaque nouvelle DB tenant doit être initialisée avec le schéma complet (34 tables + index + contraintes). Actuellement, `alembic upgrade head` opère sur `DATABASE_URL`. En multi-tenant, il faut pouvoir cibler une DB tenant spécifique. De plus, les migrations futures (Epic 3+) doivent s'appliquer à tous les tenants actifs.

## Objectif

Créer un système de migration distribuée : `alembic upgrade head` sur la DB master + un script qui applique les migrations sur toutes les DB tenants actives. Créer un helper `init_tenant_db(db_url)` utilisé par `TenantRegistry.create_tenant()`.

## Critères d'acceptation

- [ ] `backend/migrations/` (existant) : point d'entrée Alembic pour les DB tenants (inchangé dans structure)
- [ ] `backend/master_migrations/` (nouveau) : migrations séparées pour la master DB
- [ ] `backend/tenant_db_init.py` :
  - `init_tenant_db(db_url: str)` : crée le schéma complet via `Base.metadata.create_all(engine)` OU via `alembic upgrade head` (avec `--url` dynamique)
  - `run_migrations_all_tenants()` : récupère tous les tenants actifs depuis master DB, applique `alembic upgrade head` sur chacun
- [ ] CLI : `python cli_admin.py migrate all` → applique migrations sur tous les tenants
- [ ] CLI : `python cli_admin.py migrate --slug cabinet-dupont` → applique sur un seul tenant
- [ ] Gestion des erreurs : si une migration échoue sur un tenant, les autres continuent (log d'erreur, pas d'arrêt global)
- [ ] Idempotent : relancer `init_tenant_db` sur une DB déjà initialisée → pas d'erreur
- [ ] Tests : `init_tenant_db` sur DB vide crée toutes les tables attendues

## Definition of Done

- Création d'un tenant via CLI initialise la DB complètement
- Script de migration distribuée fonctionnel
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/tenant_db_init.py` (nouveau)
- `backend/master_migrations/` (nouveau)
- `backend/cli_admin.py` (commande `migrate`)
- `backend/tenant_registry.py` (appel `init_tenant_db` à la création)
