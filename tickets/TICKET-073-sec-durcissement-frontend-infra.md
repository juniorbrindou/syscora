# TICKET-073 — Durcissement frontend & infra (SEC-013, SEC-015 à SEC-018)

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | sécurité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / infra |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-066](./TICKET-066-sec-cors-allowlist.md) (CORS prod) |
| **Référence audit** | [SEC-013](../security_best_practices_report.md) … [SEC-018](../security_best_practices_report.md) |

## Contexte

L'audit sécurité (synthèse **Moyen** et **Faible**) signale : en-têtes HTTP absents dans nginx, credentials PostgreSQL en clair dans docker-compose, ECharts CDN sans SRI, profil utilisateur en `localStorage`, proxy dev permissif.

## Objectif

Renforcer la posture defense-in-depth côté livraison frontend et configuration déploiement.

## Critères d'acceptation

- [ ] **SEC-013** : nginx — `X-Content-Type-Options`, `X-Frame-Options` ou CSP `frame-ancestors`, `Referrer-Policy` ; CSP `script-src` minimale documentée
- [ ] **SEC-015** : secrets docker-compose via `.env` / Docker secrets (doc, pas de mots de passe prod commités)
- [ ] **SEC-016** : ECharts self-hosted dans le bundle **ou** CDN avec attribut `integrity` + version pinnée
- [ ] **SEC-017** : réduire surface XSS — profil user en mémoire (signal) ; rechargement via `/api/auth/me` au boot ; retirer `localStorage` pour `syscora_user` si possible sans régression UX
- [ ] **SEC-018** : commentaire README — `proxy.conf.json` réservé au dev local
- [ ] Build production Angular + nginx testé manuellement

## Definition of Done

- `nginx.conf` + frontend alignés ; doc déploiement à jour
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `frontend/nginx.conf`
- `frontend/src/index.html`
- `frontend/src/app/services/auth.service.ts`
- `docker-compose.yml`
- `.env.example` (si créé)
- `README.md`
