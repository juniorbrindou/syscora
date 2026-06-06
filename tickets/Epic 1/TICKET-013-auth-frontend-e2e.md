# TICKET-013 — Auth frontend bout-en-bout

| Champ | Valeur |
|---|---|
| **Phase** | 1 — Core |
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Module** | Frontend / Auth |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-011, TICKET-012 |

## Critères d'acceptation

- [x] Nouvel utilisateur → email verification → login OK
- [x] Forgot password → reset → login avec nouveau MDP
- [x] Login sans verification → message explicite API
- [x] Routes publiques accessibles sans authGuard

## Livrables

- Pages login, verify-email, forgot-password, reset-password finalisées
- Helper `api-error.ts` pour parser `ErrorResponse.message`
- Tests smoke Vitest `login.spec.ts`
- Fix comparaison dates UTC dans `router_auth.py` (verify/reset)
