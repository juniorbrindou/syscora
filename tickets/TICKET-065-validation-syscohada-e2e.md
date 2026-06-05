# TICKET-065 — Scénario validation SYSCOHADA bout en bout

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Plans comptables / Qualité |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-060](./TICKET-060-ui-switch-plan-pcg-syscohada.md) · [TICKET-064](./TICKET-064-tests-e2e-ci-frontend.md) · [Epic 1/034](../Epic 1/TICKET-034-chart-syscohada-v1-yaml.md) |

## Contexte

Le seed SYSCOHADA (034) et les règles plan-aware (036) sont livrés côté backend. Il manque un scénario de validation produit complet : bascule plan → saisie écriture → facture → export FEC/PDF avec comptes SYSCOHADA.

## Objectif

Documenter et automatiser (pytest et/ou E2E) un parcours SYSCOHADA de bout en bout prouvant la cohérence Epic 2.

## Critères d'acceptation

- [ ] Script ou test : `PUT plan SYSCOHADA` → comptes SYSCOHADA actifs
- [ ] Saisie GL ou facture utilisant numéros comptes SYSCOHADA
- [ ] Export FEC contient écritures avec plan SYSCOHADA
- [ ] Export PDF facture OK avec paramètres société BDD
- [ ] Checklist manuelle dans ticket ou `tickets/` doc validation
- [ ] Intégré CI (pytest minimum ; E2E optionnel)

## Definition of Done

- Critère de clôture Epic 2 / v2.0.0 validé par scénario vert

## Fichiers impactés

- `backend/tests/test_syscohada_e2e.py` (nouveau)
- `frontend/e2e/` (optionnel)
- `tickets/PHASES.md` (critères v2.0.0)
