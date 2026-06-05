# TICKET-015 — UI journal d'audit (admin)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P1 — Critique |
| **Statut** | ouvert |
| **Module** | Administration |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013 ; backend [DAM/002](./DAM/TICKET-002-audit-log-transversal.md) |

## Objectif

Page admin listant `GET /api/audit-logs` avec pagination, filtre `resource_type`, affichage user/email, date, action, détails.

## Critères d'acceptation

- [ ] Route `/admin/audit` ou entrée menu (permission `audit.read`)
- [ ] Table paginée + filtre type ressource
- [ ] Non-admin → 403 ou menu masqué
- [ ] `api.service.getAuditLogs(skip, limit, resourceType?)`

## Fichiers impactés

- Nouvelle page `frontend/src/app/pages/audit/`
- `app.routes.ts`, `router_menu` si besoin
- `api.service.ts`, `models/index.ts`
