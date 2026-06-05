# TICKET-053 — Audit imports bancaires et changement plan PCG

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Audit |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [Epic 1/002](../Epic 1/TICKET-002-audit-log-transversal.md) · [Epic 1/005](../Epic 1/TICKET-005-import-ofx-mt940.md) · `router_pcg.py` |

## Contexte

Les imports bancaires (CSV/OFX/MT940) sont partiellement audités via trésorerie. Le changement de plan comptable (`PUT /api/pcg/plan`) est une action admin critique non tracée explicitement.

## Objectif

Compléter l'audit sur les imports bancaires (succès et échec si pertinent) et tracer le switch PCG ↔ SYSCOHADA.

## Critères d'acceptation

- [ ] Import OFX/MT940/CSV : audit CREATE avec nom fichier, nb lignes importées
- [ ] Import en échec (400) : audit optionnel avec détail erreur (décision documentée)
- [ ] `PUT /pcg/plan` : audit UPDATE avec ancien plan → nouveau plan
- [ ] Tests pytest pour chaque route auditée
- [ ] Entrées filtrables dans UI audit (Tresorerie / PlanComptable)

## Definition of Done

- Matrice audit mise à jour ; tests CI verts

## Fichiers impactés

- `backend/router_tresorerie.py`
- `backend/router_pcg.py`
- `backend/tests/test_tresorerie.py`
- `backend/tests/test_pcg.py`
