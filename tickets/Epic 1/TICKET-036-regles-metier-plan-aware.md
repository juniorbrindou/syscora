# TICKET-036 — Règles métier plan-aware (GL, tiers, rapports)

| Champ | Valeur |
|---|---|
| **Phase** | 5 — Plans comptables |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Grand livre / Tiers / Rapports |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité le** | — |
| **Traité par** | — |
| **Dépendances** | TICKET-035 |
| **Référence** | [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md) |

## Contexte

Au-delà de la facturation, d’autres modules supposent PCG : format numéro, sens des soldes, comptes par défaut import bancaire, FEC.

## Objectif

Centraliser les règles par plan actif et valider cohérence écriture ↔ plan.

## Périmètre

### In scope

- Validator : compte utilisé ∈ plan actif (`chart_of_accounts` match)
- `budget_service` : orientation solde selon classe du **plan actif**
- Import bancaire / rapprochement : compte banque via `PlanCompteConfig`
- Auxiliaires tiers : préfixe/format selon collectif du plan
- Snapshot `chart_of_accounts` sur `EcritureGrandLivre` (optionnel, recommandé)

### Out of scope

- Export FEC complet (→ 023)
- Conversion inter-plans

## Critères d'acceptation

- [ ] Impossible de saisir une écriture GL avec compte d’un autre plan
- [ ] Tests import bancaire + rapprochement passent en PCG et SYSCOHADA
- [ ] Bascule plan refusée si écritures existent sur l’ancien plan (HTTP 409 + message)
- [ ] Documentation règle bascule dans ARCHITECTURE

## Fichiers impactés

- `backend/gl_validation.py`, `backend/router_grand_livre.py`
- `backend/facturation_comptable.py`, `backend/matching_service.py`
- `backend/router_pcg.py` (garde bascule plan)
