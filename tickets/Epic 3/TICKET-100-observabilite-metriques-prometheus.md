# TICKET-100 — Observabilité : métriques Prometheus par tenant

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 4 — Industrialisation prod |
| **Priorité** | P3 |
| **Statut** | ouvert |
| **Module** | Backend / Observabilité |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-096 |

## Contexte

Avec plusieurs tenants en production, il faut des métriques pour monitorer la santé de chaque tenant : requêtes par seconde, latence, erreurs 5xx, utilisation des connexions DB. Prometheus + Grafana est le stack standard pour ce type d'observabilité.

## Objectif

Exposer des métriques Prometheus depuis l'API FastAPI, avec le label `tenant` pour filtrer par client. Configurer un dashboard Grafana de base pour surveiller la plateforme.

## Critères d'acceptation

- [ ] Ajout de `prometheus-fastapi-instrumentator` (ou `starlette-prometheus`) dans `requirements.txt`
- [ ] Endpoint `GET /metrics` exposé (format Prometheus text) — sécurisé par IP allowlist ou token secret
- [ ] Métriques exposées :
  - `http_requests_total{method, path, tenant, status}` — compteur par requête
  - `http_request_duration_seconds{method, path, tenant}` — histogramme latence
  - `tenant_db_pool_connections{tenant}` — connexions DB actives par tenant
  - `tenant_active_count` — nombre de tenants actifs (gauge)
  - `backup_last_success_timestamp{tenant}` — dernier backup réussi (depuis backup_log)
- [ ] Service Prometheus dans `docker-compose.yml` (scrape `api:8000/metrics` toutes les 15s)
- [ ] Service Grafana dans `docker-compose.yml` avec dashboard importé automatiquement
- [ ] Dashboard Grafana `Docs/grafana-dashboard.json` : overview multi-tenant (requêtes/s, p95 latence, erreurs 5xx)
- [ ] Alerte Prometheus : tenant avec taux d'erreur > 5% sur 5 min → alert rule

## Definition of Done

- Métriques visibles dans Grafana avec filtre par tenant
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/requirements.txt` (ajout prometheus-fastapi-instrumentator)
- `backend/main.py` (enregistrement /metrics)
- `docker-compose.yml` (services prometheus + grafana)
- `Docs/grafana-dashboard.json` (nouveau)
- `backend/.env.example` (METRICS_SECRET_TOKEN)
