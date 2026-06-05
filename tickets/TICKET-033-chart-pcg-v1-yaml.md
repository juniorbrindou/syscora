# TICKET-033 — Chart PCG V1 (données YAML)

| Champ | Valeur |
|---|---|
| **Phase** | 5 — Plans comptables |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | PCG |
| **Effort estimé** | L (5–8 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-032 |
| **Référence** | [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md) |

## Contexte

Le seed PCG actuel couvre ~45 comptes. Une PME française nécessite classes 1–7 complètes au minimum sur les comptes usuels (tiers, trésorerie, charges/produits courants, immobilisations, capitaux).

## Objectif

Chart PCG V1 externalisé en YAML, importé par le seeder, avec comptes collectifs et rôles système marqués.

## Périmètre

### In scope

- `seeders/plans/pcg/metadata.yaml` + `comptes.yaml` (~150–250 comptes)
- Classes 1–7 avec libellés PCG 2005/2025 alignés
- Marquage `system_role` : CLIENT, FOURNISSEUR, BANQUE, CAISSE, TVA_COLLECTEE, TVA_DEDUCTIBLE, CAPITAL, RESULTAT
- Comptes collectifs (`is_collectif=true`) : 401000, 411000, 512000, etc.
- Hiérarchie minimale : collectif → compte imputable où pertinent

### Out of scope

- Plan complet ANC (>800 comptes)
- Rubriques table dédiée (palier V2)

## Critères d'acceptation

- [ ] Seed PCG V1 idempotent ; `seed_version` = 1
- [ ] Tous les `system_role` requis présents et uniques
- [ ] Tests : émission facture trouve comptes via rôles, pas numéros en dur
- [ ] GET `/pcg/comptes?plan=PCG` retourne chart V1

## Fichiers impactés

- `backend/seeders/plans/pcg/**`
- `backend/seeders/plans/pcg_seeder.py`
- Tests régression facturation PCG
