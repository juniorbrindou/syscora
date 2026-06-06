# TICKET-094 — Frontend : indicateur tenant courant dans le shell

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 3 — Frontend multi-tenant |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / Layout |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-090 |

## Contexte

L'utilisateur doit toujours savoir dans quel tenant il travaille. L'indicateur de tenant courant dans le shell (header ou sidebar) est une exigence UX de base pour un logiciel multi-tenant. Il doit être visible en permanence et, si l'utilisateur a accès à plusieurs tenants, permettre un switch rapide.

## Objectif

Ajouter un badge/indicateur de tenant courant dans `layout/shell.ts`. Si l'utilisateur a accès à plusieurs tenants, ajouter un menu déroulant de switch de société.

## Critères d'acceptation

- [ ] Badge tenant dans le header : nom de la société + plan (PCG/SYSCOHADA) en badge coloré
  - Plan PCG : badge bleu
  - Plan SYSCOHADA : badge vert
- [ ] Pour les users mono-tenant : badge seul, pas interactif
- [ ] Pour les users multi-tenant : menu déroulant au click du badge → liste des sociétés accessibles
  - Click sur une autre société → POST `/api/auth/switch-tenant` → nouveau JWT → rechargement du dashboard
- [ ] Backend `POST /api/auth/switch-tenant` : valide que l'user a accès au nouveau tenant → émet nouveau JWT avec `tenant` mis à jour
- [ ] Indicateur de statut tenant : si `trial` → badge orange "Essai" avec date d'expiration au survol
- [ ] Design : cohérent avec le theme actuel (pas de refonte du shell)
- [ ] Tests Vitest : badge affiché avec le bon nom et plan

## Definition of Done

- Badge tenant visible dans le shell sur toutes les pages protégées
- Switch de tenant fonctionnel pour les users multi-tenant
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `frontend/src/app/layout/shell.ts` (+ template)
- `frontend/src/app/services/tenant-store.service.ts`
- `backend/router_auth.py` (nouveau endpoint `POST /auth/switch-tenant`)
- `backend/schemas.py` (SwitchTenantRequest)
