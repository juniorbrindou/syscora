# TICKET-015 — UI journal d'audit (admin)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Critères d'acceptation

- [x] Route `/admin/audit` + entrée menu (permission `audit.read`)
- [x] Table paginée + filtre type ressource
- [x] Non-admin → menu masqué + guard
- [x] `api.service.getAuditLogs(skip, limit, resourceType?)`
