# TICKET-152 — Nginx — rate limiting + timeouts proxy

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Infrastructure |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Infrastructure / Nginx |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 151 |

## Contexte

Le rate limiting est actuellement implémenté côté FastAPI (en mémoire / Redis). Problème : les requêtes atteignent Python avant d'être limitées, consommant du CPU et des connexions DB inutilement. Un attaquant peut épuiser les file descriptors du processus uvicorn avant que le rate limiter ne réagisse.

De plus, `nginx.conf` ne configure pas de timeouts sur le proxy → si l'API bloque (export 5 minutes), Nginx maintient la connexion indéfiniment, saturant les connexions.

## Objectif

Ajouter un rate limiting Nginx en amont du proxy, configurer des timeouts proxy appropriés et durcir les headers de sécurité HTTP.

## Critères d'acceptation

### Rate limiting
- [ ] Zone `limit_req_zone $binary_remote_addr zone=api:10m rate=30r/s;` définie en contexte `http`
- [ ] Zone `limit_req_zone $binary_remote_addr zone=auth:10m rate=5r/m;` pour les routes auth (plus restrictif)
- [ ] `location /api/` : `limit_req zone=api burst=50 nodelay;`
- [ ] `location /api/auth/` : `limit_req zone=auth burst=3 nodelay;`
- [ ] Réponse 429 avec body JSON : `{"success":false,"message":"Trop de requêtes. Réessayez dans un moment."}`

### Timeouts proxy
- [ ] `proxy_connect_timeout 5s;`
- [ ] `proxy_send_timeout 60s;`
- [ ] `proxy_read_timeout 120s;` (permet les exports longs jusqu'à 2 min)
- [ ] `client_max_body_size 5m;` (pour les uploads de logo — actuel doit être vérifié)

### Headers de sécurité HTTP
- [ ] `X-Content-Type-Options: nosniff`
- [ ] `X-Frame-Options: DENY`
- [ ] `Referrer-Policy: strict-origin-when-cross-origin`
- [ ] `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- [ ] `Content-Security-Policy` basique : `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline';`

### Tests
- [ ] `ab -n 100 -c 20 http://localhost:8085/api/health` → réponses 200 et quelques 429 (pas de crash)
- [ ] Vérifier headers avec `curl -I http://localhost:8085`

## Definition of Done

- Rate limiting actif sur `/api/auth/` (5 req/min par IP)
- Tous les security headers présents
- Timeouts configurés

## Fichiers impactés

- `frontend/nginx.conf` (ou `frontend/nginx/nginx.conf` selon structure)
