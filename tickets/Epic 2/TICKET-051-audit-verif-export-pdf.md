# TICKET-051 — Matrice audit : vérifier export PDF facture

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Audit / Facturation |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [Epic 1/040](../Epic 1/TICKET-040-audit-export-pdf-facture.md) |

## Contexte

Le ticket **040** (Epic 1) a ajouté l'audit sur `GET /api/factures/{id}/pdf`. Ce ticket Epic 2 vérifie la couverture complète : test pytest vert, visibilité UI audit, documentation matrice.

## Objectif

Valider et documenter que l'export PDF facture est bien tracé ; corriger les écarts résiduels (action enum, libellé badge).

## Critères d'acceptation

- [ ] `backend/tests/test_facturation_pdf.py` contient assertion audit post-export
- [ ] Entrée visible page **Journal d'audit** (filtre Facture)
- [ ] Export refusé (BROUILLON) ne crée pas d'entrée
- [ ] Ligne ajoutée dans matrice audit interne (commentaire STATUS ou doc ticket 056)
- [ ] Si action `UPDATE` utilisée : libellé `details` contient « Export PDF »

## Definition of Done

- Aucune régression PDF ; tests CI verts

## Fichiers impactés

- `backend/router_facturation.py`
- `backend/tests/test_facturation_pdf.py`
- `frontend/src/app/pages/audit/audit.ts` (vérif affichage)
