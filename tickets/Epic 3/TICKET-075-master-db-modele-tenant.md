# TICKET-075 — Master DB : modèle Tenant, TenantConfig, SuperAdmin

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 1 — Fondation tenant |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Base de données |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-074 |

## Contexte

La base master (syscora_master) est le registre central de la plateforme. Elle ne contient aucune donnée métier comptable : uniquement les métadonnées des tenants (clients), leur URL de connexion DB, leur chemin de fichiers et la liste des super-administrateurs de la plateforme.

## Objectif

Créer la base de données master et ses modèles ORM dans un fichier `backend/master_models.py` séparé des modèles métier. Créer la migration Alembic correspondante pour la master DB.

## Critères d'acceptation

- [ ] `backend/master_models.py` créé avec les tables :
  - `Tenant` : id, slug(unique, index), name, status(active/suspended/trial/archived), plan(PCG/SYSCOHADA), db_url, files_path, created_at, expires_at(nullable)
  - `TenantConfig` : id, tenant_id(FK), key, value — paires clé/valeur par tenant
  - `SuperAdmin` : id, email(unique), hashed_password, is_active, created_at — séparé des users métier
- [ ] `backend/master_database.py` : engine + SessionLocal dédiés à la master DB (URL depuis `MASTER_DATABASE_URL`)
- [ ] Migration Alembic `master/` (répertoire séparé) : `alembic init backend/master_migrations`
- [ ] `.env.example` mis à jour avec `MASTER_DATABASE_URL`
- [ ] Script de seed master : crée le super-admin initial (email + password depuis env)
- [ ] Contrainte : `Tenant.slug` = alphanumérique + tirets, max 63 chars (limite PostgreSQL)
- [ ] Index sur `Tenant.slug` pour résolution rapide

## Definition of Done

- Tables master créées et migrées via `alembic upgrade head` (master)
- Super-admin initial créé au boot
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/master_models.py` (nouveau)
- `backend/master_database.py` (nouveau)
- `backend/master_migrations/` (nouveau répertoire Alembic)
- `backend/seeders/master_seed.py` (nouveau)
- `backend/.env.example` (ajout `MASTER_DATABASE_URL`)
- `docker-compose.yml` (ajout variable env)
