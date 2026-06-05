# TICKET-034 — Chart SYSCOHADA V1 (données YAML)

| Champ | Valeur |
|---|---|
| **Phase** | 5 — Plans comptables |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | SYSCOHADA |
| **Effort estimé** | L (5–8 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-032 |
| **Référence** | [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md) |

## Contexte

SYSCOHADA révisé 2017 utilise 8 classes et une numérotation plus courte (`411`, `521`, `4431`…). Le seed actuel est un échantillon ; la facturation et les paiements supposent encore des numéros PCG.

## Objectif

Chart SYSCOHADA V1 en YAML, cohérent avec les règles OHADA, prêt pour bascule plan actif.

## Périmètre

### In scope

- `seeders/plans/syscohada/metadata.yaml` + `comptes.yaml`
- Classes 1–8 avec libellés SYSCOHADA
- `system_role` analogues au PCG (numéros SYSCOHADA)
- Validation `numero_pattern` plan (1–4 chiffres, pas de zéros padding forcé)
- Classe 8 (charges/produits HAO) : comptes minimum cession + exceptionnel

### Out of scope

- Conversion automatique PCG ↔ SYSCOHADA
- Multi-devise OHADA

## Critères d'acceptation

- [ ] Bascule `PUT /pcg/plan` → SYSCOHADA expose chart complet V1
- [ ] Tests facturation avec plan SYSCOHADA actif passent
- [ ] Numéros auxiliaires tiers compatibles format SYSCOHADA
- [ ] `seed_version` SYSCOHADA = 1

## Fichiers impactés

- `backend/seeders/plans/syscohada/**`
- `backend/seeders/plans/syscohada_seeder.py`
- `backend/tests/test_facturation_gl.py` (parametrize plan)
