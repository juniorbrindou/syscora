# TICKET-052 — Audit export FEC

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Audit / Rapports |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [Epic 1/002](../Epic 1/TICKET-002-audit-log-transversal.md) · [Epic 1/023](../Epic 1/TICKET-023-ui-rapports-fec.md) |

## Contexte

`GET /api/rapports/fec` (`router_rapports.py`) génère un export réglementaire sans appel à `log_audit`. Le ticket 040 identifiait cet écart comme action sensible à tracer.

## Objectif

Enregistrer une entrée d'audit à chaque export FEC réussi avec période, utilisateur et IP.

## Critères d'acceptation

- [ ] `log_audit` après génération FEC réussie (HTTP 200)
- [ ] `details` : période exportée, format (FEC standard)
- [ ] `resource_type` approprié (ex. `Rapport` ou `PeriodeComptable`)
- [ ] Test pytest : export FEC authentifié → 1 entrée audit
- [ ] Export refusé (période invalide) → pas d'audit
- [ ] Visible dans journal audit frontend

## Definition of Done

- Test automatisé ; pas de régression contenu fichier FEC

## Fichiers impactés

- `backend/router_rapports.py`
- `backend/tests/test_rapports.py` (ou nouveau test audit FEC)
