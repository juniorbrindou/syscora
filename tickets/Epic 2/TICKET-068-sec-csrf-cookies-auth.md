# TICKET-068 — Protection CSRF auth par cookies (SEC-003)

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | sécurité |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend + Frontend |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-066](./TICKET-066-sec-cors-allowlist.md) (CORS strict) |
| **Référence audit** | [SEC-003](../security_best_practices_report.md) · FASTAPI-CSRF-001 |

## Contexte

L'authentification repose sur cookies HttpOnly (`access_token`, `refresh_token`) et le frontend envoie `withCredentials: true` sur toutes les requêtes API. Aucune protection CSRF (token synchronizer, validation Origin) n'est en place sur les mutations POST/PUT/PATCH/DELETE.

## Objectif

Protéger les endpoints state-changing authentifiés par cookie contre les requêtes cross-site forgées.

## Critères d'acceptation

- [ ] Stratégie documentée : double-submit cookie **ou** header `X-CSRF-Token` **ou** auth Bearer-only (choix tranché dans le ticket)
- [ ] Toutes les routes mutantes protégées (sauf auth publique login/register/forgot)
- [ ] Frontend envoie le token CSRF sur les requêtes mutantes si applicable
- [ ] Validation `Origin`/`Referer` en defense-in-depth sur mutations sensibles
- [ ] Tests pytest + scénario manuel : requête cross-origin sans token rejetée (403)
- [ ] `SameSite` cookies revu et documenté (Lax vs Strict)

## Definition of Done

- Backend + frontend alignés ; pas de régression login/logout/refresh
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `backend/main.py` ou middleware CSRF dédié
- `backend/router_auth.py`
- `frontend/src/app/interceptors/auth.interceptor.ts`
- `backend/tests/test_auth.py`
