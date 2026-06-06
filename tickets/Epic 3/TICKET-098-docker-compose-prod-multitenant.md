# TICKET-098 — Docker Compose production multi-tenant

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 4 — Industrialisation prod |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Infrastructure / Déploiement |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-095 |

## Contexte

Le `docker-compose.yml` actuel est conçu pour une seule DB (mono-tenant). En multi-tenant, il faut : une DB master séparée, des volumes pour les fichiers tenant, Redis, et la possibilité de créer des DBs tenant à la volée (PostgreSQL supporte plusieurs bases dans un même serveur).

## Objectif

Refactoriser `docker-compose.yml` pour la production multi-tenant. Créer un `docker-compose.prod.yml` pour l'override de prod. Maintenir `docker-compose.yml` pour le développement.

## Critères d'acceptation

- [ ] `docker-compose.yml` (dev) :
  - Service `db` PostgreSQL unique (gère plusieurs bases : master + tenants)
  - Service `db_master` optionnel ou master DB dans la même instance PostgreSQL (schéma différent)
  - Service `redis` ajouté (port 6379)
  - Volume `tenants_files` monté dans l'API pour `TENANTS_FILES_ROOT`
  - Variable `MASTER_DATABASE_URL` dans le service API
- [ ] `docker-compose.prod.yml` (override prod) :
  - `api` : réplicas (`deploy.replicas: 2`), restart policy, resource limits
  - `web` : idem
  - `db` : volume externe (pas de recréation accidentelle), backup volume
  - `redis` : persistance AOF activée
  - Suppression des ports exposés en dev (sécurité)
- [ ] Séparation dev/prod avec `docker-compose -f docker-compose.yml -f docker-compose.prod.yml up`
- [ ] Health checks sur tous les services (db, redis, api, web)
- [ ] Réseau interne Docker (les services ne sont pas exposés directement, sauf via reverse proxy)
- [ ] Variable `POSTGRES_MULTIPLE_DATABASES` ou script init PostgreSQL pour créer plusieurs bases

## Definition of Done

- Démarrage complet avec `docker-compose up -d` → tous les services healthy
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `docker-compose.yml` (refactorisé)
- `docker-compose.prod.yml` (nouveau)
- `backend/.env.example` (ajout MASTER_DATABASE_URL, REDIS_URL, TENANTS_FILES_ROOT)
- `backend/docker/init-db.sh` (script init PostgreSQL multi-base, si nécessaire)
