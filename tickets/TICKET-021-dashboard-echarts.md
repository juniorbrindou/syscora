# TICKET-021 — Dashboard KPIs et graphiques ECharts

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Dashboard |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013 |

## Objectif

Enrichir le dashboard avec KPIs dynamiques (`/api/dashboard/kpis`), répartition et évolution via ECharts.

## Critères d'acceptation

- [ ] Cartes KPI (CA, charges, marge, etc. selon API)
- [ ] Graphiques répartition + évolution mensuelle
- [ ] Chargement / erreur / empty states
- [ ] Responsive chart resize

## Fichiers impactés

- `frontend/src/app/pages/dashboard/*`
- Dépendance `echarts` ou `ngx-echarts` si absente
