# TICKET-071 — Supprimer mot de passe en clair dans emails (SEC-006)

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | sécurité |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |
| **Référence audit** | [SEC-006](../security_best_practices_report.md) · FASTAPI-RESP-001 |

## Contexte

À la création d'utilisateur (`router_users.py:80-86`), le mot de passe est passé à `send_verification_email(..., user_data.password)` et inclus en clair dans le corps de l'email (`email_service.py:94-100`). Même pattern dans `send_welcome_email`.

## Objectif

Ne plus transmettre de secrets par email ; l'utilisateur définit son mot de passe via un flux sécurisé (lien token, comme reset-password).

## Critères d'acceptation

- [ ] Création user : email d'activation **sans** mot de passe en clair
- [ ] Flux « définir mot de passe » via token à usage unique (réutiliser ou étendre reset-password / verify-email)
- [ ] `send_welcome_email` ne contient plus de mot de passe (supprimer ou remplacer)
- [ ] Paramètre `temp_password` retiré ou ignoré de `send_verification_email`
- [ ] Tests email_service / router_users mis à jour
- [ ] UX admin : message clair « l'utilisateur recevra un lien d'activation »

## Definition of Done

- Aucune occurrence de mot de passe en clair dans les templates email
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `backend/router_users.py`
- `backend/email_service.py`
- `backend/router_auth.py` (si nouveau endpoint set-password)
- `frontend/src/app/pages/` (formulaire activation si nécessaire)
- `backend/tests/`
