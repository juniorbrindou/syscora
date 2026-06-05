# TICKET-013 — Auth frontend bout-en-bout

| Champ | Valeur |
|---|---|
| **Phase** | 1 — Core |
| **Priorité** | P1 — Critique |
| **Statut** | ouvert |
| **Module** | Frontend / Auth |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-011, TICKET-012 |

## Contexte

Travail en cours non commité : `verify-email`, adaptations `login`, routes auth. Backend refuse login si `is_email_verified=false`.

## Objectif

Parcours auth complet et commité : login, verify-email, forgot/reset password, messages d’erreur clairs.

## Périmètre

### In scope

- Finaliser pages : login, verify-email, forgot-password, reset-password
- `api.service.ts` : verify, resend, forgot, reset (si manquant)
- UX : message « vérifiez votre email », renvoi verification
- Tests Vitest sur composants auth (smoke)
- Commit frontend auth isolé

### Out of scope

- OAuth / Keycloak
- 2FA

## Critères d'acceptation

- [ ] Nouvel utilisateur → email verification → login OK
- [ ] Forgot password → reset → login avec nouveau MDP
- [ ] Login sans verification → message explicite API
- [ ] Routes publiques accessibles sans authGuard

## Fichiers impactés

- `frontend/src/app/pages/login/*`
- `frontend/src/app/pages/verify-email/*`
- `frontend/src/app/pages/forgot-password/*`
- `frontend/src/app/pages/reset-password/*`
- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/app.routes.ts`
