# TICKET-116 — Filtres factures en badges (type & statut)

| Champ | Valeur |
|---|---|
| **Epic** | Fix 1 — Correctifs post-v4.0.0 |
| **Version cible** | v4.0.x |
| **Phase** | fix |
| **Priorité** | P3 |
| **Statut** | terminé |
| **Module** | Frontend / Facturation |
| **Effort estimé** | S |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-06 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | — |

## Contexte

Sur `/factures`, les filtres type et statut étaient des `<select>`. L'utilisateur souhaite des **badges cliquables**, alignés sur les badges des colonnes TYPE et STATUT du tableau.

## Reproduction

1. Ouvrir `/factures`
2. Observer les filtres en listes déroulantes

## Comportement

| Attendu | Observé (avant fix) |
|---|---|
| Filtres type et statut visibles comme badges | Selects HTML |

## Objectif

Remplacer les selects par des rangées de badges cliquables avec état actif et couleurs cohérentes (vente/achat, brouillon/émise/payée/annulée).

## Critères d'acceptation

- [x] Badges type : Toutes, Ventes, Achats
- [x] Badges statut : Tous statuts, Brouillon, Émises, Payées, Annulées
- [x] Clic filtre la liste comme avant
- [x] État actif visuellement distinct
- [x] Couleurs alignées sur les badges du tableau
- [x] Modale création : badges pill Vente/Achat + aide contextuelle

## Definition of Done

- Fix mergé + ticket archivé dans `Epic Fix 1/`

## Fichiers impactés

- `frontend/src/app/pages/factures/factures.ts`
