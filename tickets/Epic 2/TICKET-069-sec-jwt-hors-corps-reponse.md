# TICKET-069 — Retirer JWT du corps de réponse login (SEC-004)

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | sécurité |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend + Frontend |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |
| **Référence audit** | [SEC-004](../security_best_practices_report.md) · FASTAPI-AUTH-002 |

## Contexte

`/api/auth/login` renvoie `access_token` dans le JSON **et** le pose en cookie HttpOnly (`router_auth.py:81-82`). Le JWT devient lisible par JavaScript, logs proxy et extensions — contredisant le modèle cookie-only.

## Objectif

Aligner le contrat login : cookie HttpOnly comme seul transport du JWT ; corps de réponse limité au profil utilisateur.

## Critères d'acceptation

- [ ] Réponse login : `user` uniquement (ou schéma `LoginResponse` sans `access_token`)
- [ ] Frontend ne lit plus `access_token` depuis le body (`auth.service.ts`, modèle `Token`)
- [ ] Session restaurée via cookie + `/api/auth/me` (déjà partiellement en place)
- [ ] Schéma OpenAPI / `schemas.Token` adapté ou déprécié proprement
- [ ] Tests auth mis à jour (login, checkSession, logout)
- [ ] Aucune régression export PDF / appels API authentifiés

## Definition of Done

- Backend + frontend ; tests verts
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `backend/router_auth.py`
- `backend/schemas.py`
- `frontend/src/app/services/auth.service.ts`
- `frontend/src/app/models/index.ts`
- `backend/tests/test_auth.py`
