# TICKET-095 — Rate limiting Redis : remplacement du limiter in-memory

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 4 — Industrialisation prod |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Infrastructure |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Le rate limiter actuel (`InMemoryRateLimiter` dans `auth.py`) stocke les compteurs en mémoire Python. En multi-instance (plusieurs workers uvicorn ou plusieurs replicas Docker), chaque processus a son propre compteur → le rate limiting est contournable en distribuant les requêtes. Redis est la solution standard pour le rate limiting distribué.

## Objectif

Remplacer `InMemoryRateLimiter` par un rate limiter Redis. Ajouter un rate limiting par tenant en plus du rate limiting global (pour éviter qu'un tenant saturé n'impacte les autres).

## Critères d'acceptation

- [ ] Ajout de Redis comme service dans `docker-compose.yml` (image `redis:7-alpine`)
- [ ] `backend/rate_limiter.py` (nouveau) : `RedisRateLimiter` utilisant `redis-py` ou `aioredis`
  - Sliding window algorithm (ZADD + ZREMRANGEBYSCORE + ZCARD)
  - Clés Redis : `rate:{endpoint}:{ip}` pour les limites globales
  - Clés Redis tenant : `rate:{endpoint}:{tenant_slug}:{ip}` pour les limites par tenant
- [ ] Limites configurables via env : `RATE_LIMIT_LOGIN=5/min`, `RATE_LIMIT_REFRESH=10/min`, etc.
- [ ] Fallback : si Redis indisponible → warning log + fallback sur in-memory (pas d'erreur 500)
- [ ] `REDIS_URL` variable env (défaut `redis://localhost:6379/0`)
- [ ] `auth.py` : `InMemoryRateLimiter` remplacé par `RedisRateLimiter`
- [ ] Limites supplémentaires : `POST /api/ecritures` → 100/min par tenant (anti-spam saisie)
- [ ] Header `X-RateLimit-Remaining` retourné sur les endpoints limités
- [ ] Tests : mock Redis, vérification dépassement limite → 429

## Definition of Done

- Rate limiting fonctionnel en multi-instance
- Redis ajouté au Docker Compose
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/rate_limiter.py` (nouveau)
- `backend/auth.py` (remplacement InMemoryRateLimiter)
- `backend/main.py` (connexion Redis au lifespan)
- `backend/requirements.txt` (ajout `redis`)
- `docker-compose.yml` (service Redis)
- `backend/.env.example` (ajout `REDIS_URL`)
