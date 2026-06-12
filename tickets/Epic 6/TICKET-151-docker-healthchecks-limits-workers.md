# TICKET-151 — Docker — healthchecks + resource limits + uvicorn multi-workers

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Infrastructure |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Infrastructure / Docker |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Trois problèmes identifiés dans `docker-compose.yml` et `backend/Dockerfile` :

1. **Pas de healthchecks** : si le service `api` ou `web` crashe silencieusement, Docker ne le redémarre pas et `depends_on` ne détecte pas l'état réel. Un restart loop non détecté peut bloquer le système.

2. **Pas de resource limits** : sans `memory` et `cpu` limits, un container peut consommer 100% de la RAM du serveur (ex. : export Excel de 100k lignes, PDF complexe) → OOM killer → crash système.

3. **Uvicorn single-worker** : le `Dockerfile` lance `uvicorn main:app` sans `--workers`. Un seul process Python = si une requête bloque (export 30s), toutes les autres attendent. Sur un SaaS avec plusieurs utilisateurs simultanés, c'est inacceptable.

## Objectif

Ajouter healthchecks sur tous les services, resource limits raisonnables, et passer l'API à 4 workers uvicorn (via gunicorn).

## Critères d'acceptation

### docker-compose.yml
- [ ] Service `api` : healthcheck sur `GET /health` avec `interval: 30s`, `timeout: 10s`, `retries: 3`, `start_period: 60s`
- [ ] Service `web` : healthcheck sur `GET /` (nginx) avec `interval: 30s`, `timeout: 5s`, `retries: 3`
- [ ] Service `db` : healthcheck existant vérifié et complété si nécessaire
- [ ] Resource limits : `api` → `memory: 768M`, `cpus: '1.5'` ; `web` → `memory: 128M`, `cpus: '0.5'` ; `db` → `memory: 512M`, `cpus: '1.0'`
- [ ] `restart: unless-stopped` présent sur tous les services (déjà configuré → vérifier)

### backend/Dockerfile
- [ ] Installer `gunicorn` dans `requirements.txt`
- [ ] `CMD` modifié : `gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --timeout 120 --graceful-timeout 30`
- [ ] Variable d'env `WEB_CONCURRENCY` utilisable pour surcharger le nombre de workers en prod (`-w ${WEB_CONCURRENCY:-4}`)
- [ ] En développement local (sans Docker) : uvicorn single-worker avec `--reload` est conservé

### Tests de validation
- [ ] `docker-compose up -d --build` passe sans erreur
- [ ] `docker ps` montre tous les services `healthy` après 60s
- [ ] Requête concurrent test : 4 appels simultanés → tous répondent < 2s (validé avec `ab` ou `curl` parallèle)

## Definition of Done

- `docker-compose ps` affiche `(healthy)` sur les 3 services après démarrage
- API répond correctement à 4 requêtes simultanées
- Aucun container ne peut consommer plus de 768M RAM

## Fichiers impactés

- `docker-compose.yml`
- `backend/Dockerfile`
- `backend/requirements.txt` (ajout gunicorn)
