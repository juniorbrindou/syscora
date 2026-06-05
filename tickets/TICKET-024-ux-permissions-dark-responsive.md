# TICKET-024 — UX transversal (permissions, dark mode, responsive)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P3 — Amélioration |
| **Statut** | ouvert |
| **Module** | Transversal UI |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-015 (audit menu) recommandé |

## Objectif

- Menu sidebar filtré par permissions utilisateur (`GET /menu` + `permissions` sur `/me`)
- Mode sombre (toggle + persistance localStorage)
- Breakpoints mobile pour shell + tables principales

## Critères d'acceptation

- [ ] Items menu masqués sans permission
- [ ] Toggle dark/light fonctionnel sur toutes les pages principales
- [ ] Sidebar collapsible / drawer sur mobile
- [ ] Tables scroll horizontal ou cards sur petit écran

## Fichiers impactés

- `frontend/src/app/layout/shell.*`
- Variables CSS thème global
