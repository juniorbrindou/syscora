# TICKET-054 — Audit exports rapports comptables

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Audit / Rapports |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-052](./TICKET-052-audit-export-fec.md) · [Epic 1/023](../Epic 1/TICKET-023-ui-rapports-fec.md) |

## Contexte

Au-delà du FEC, les exports balance, compte de résultat et autres téléchargements depuis la page Rapports peuvent constituer des extractions sensibles. La matrice audit Epic 2 doit couvrir ces GET export (streaming ou fichier).

## Objectif

Auditer les exports rapports réglementaires et comptables identifiés dans `router_rapports.py` et routes associées.

## Critères d'acceptation

- [ ] Inventaire des routes export (balance, résultat, grand livre export, etc.)
- [ ] `log_audit` sur chaque export fichier réussi (liste documentée dans ticket)
- [ ] `details` : type rapport, période/filtres principaux
- [ ] Tests pytest au minimum pour balance + un second rapport
- [ ] Pas d'audit sur consultations JSON paginées (lectures simples)

## Definition of Done

- Tableau matrice audit complété dans PR ou commentaire TICKET-056

## Fichiers impactés

- `backend/router_rapports.py`
- `backend/router_grand_livre.py` (si exports GL)
- `backend/tests/test_rapports.py`
