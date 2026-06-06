# TICKET-072 — Durcissement backend API (SEC-007 à SEC-012, SEC-014)

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | sécurité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-067](./TICKET-067-sec-masquer-erreurs-internes.md) (erreurs 422 liées) |
| **Référence audit** | [SEC-007](../security_best_practices_report.md) … [SEC-012](../security_best_practices_report.md), [SEC-014](../security_best_practices_report.md) |

## Contexte

L'audit sécurité (synthèse **Moyen**) identifie plusieurs écarts backend : OpenAPI public, pas de `TrustedHostMiddleware`, rate limiting mémoire non partagé, `/auth/refresh` sans limite, `UserCreate` sans règle de mot de passe, et revue autorisation objet sur routes `{id}`.

## Objectif

Lot de durcissement backend sans changer le métier comptable.

## Critères d'acceptation

- [ ] **SEC-007** : `/docs`, `/redoc`, `/openapi.json` désactivés ou protégés en production
- [ ] **SEC-008** : `TrustedHostMiddleware` avec allowlist en production
- [ ] **SEC-010** : rate limit login/forgot documenté ; option Redis ou `limit_req` nginx documentée pour multi-workers
- [ ] **SEC-011** : rate limit sur `/auth/refresh`
- [ ] **SEC-012** : `@field_validator` mot de passe sur `UserCreate` (≥ 8 caractères, aligné reset-password)
- [ ] **SEC-014** : checklist ou test : routes `/{id}` vérifient accès objet (ownership/permission) — documenter écarts restants
- [ ] Variables d'environnement documentées (`ENV`, `ALLOWED_HOSTS`, etc.)

## Definition of Done

- Correctifs ciblés + tests où pertinent
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `backend/main.py`
- `backend/auth.py`
- `backend/router_auth.py`
- `backend/schemas.py`
- `docker-compose.yml` / nginx (rate limit edge)
- `backend/tests/`
