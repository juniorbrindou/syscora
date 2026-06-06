# TICKET-056 — Tests pytest matrice audit complète

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Audit / Qualité |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-051](./TICKET-051-audit-verif-export-pdf.md) → [TICKET-055](./TICKET-055-audit-enum-export-badge-ui.md) |

## Contexte

Les tickets 051–055 ajoutent ou vérifient l'audit sur plusieurs routes. Il manque une suite de tests consolidée garantissant la couverture documentée (matrice audit).

## Objectif

Créer `backend/tests/test_audit_matrix.py` (ou étendre `test_audit.py`) avec tests paramétrés couvrant toutes les actions auditées Epic 2.

## Critères d'acceptation

- [ ] Fichier test dédié listant routes → action → resource_type attendus
- [ ] Couverture : export PDF, FEC, imports, switch PCG, exports rapports
- [ ] Assertion : user_id, IP (mock Request), horodatage présents
- [ ] CI GitHub Actions : pytest vert
- [ ] Tableau matrice audit dans docstring ou commentaire en tête de fichier

## Definition of Done

- Aucun trou identifié dans matrice vs implémentation

## Fichiers impactés

- `backend/tests/test_audit_matrix.py` (nouveau)
- `backend/tests/test_audit.py`
