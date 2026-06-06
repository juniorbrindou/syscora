# TICKET-112 — UI exécution batch & historique

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 3 — Frontend UI |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / Analytique |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-111 |

## Contexte

Après validation preview, l'utilisateur exécute la règle et consulte l'historique.

## Objectif

- Bouton « Exécuter » avec confirmation dialog (résumé nb écritures / montant)
- Appel `executerRepartition` → toast succès + lien historique
- Onglet « Historique » sur page règle : liste exécutions (date, auteur, statut, nb écritures)
- Détail exécution : drill-down vers écritures / répartitions créées

## Critères d'acceptation

- [ ] Double confirmation si > 50 écritures impactées
- [ ] Affichage erreur partielle si backend retourne warnings
- [ ] Lien depuis écriture analytique → répartition auto source (meta ou execution_id)
- [ ] Responsive table

## Definition of Done

- E2E manuel : simulate → execute → historique visible

## Fichiers impactés

- `frontend/src/app/pages/regles-repartition/`
- `frontend/src/app/pages/ecritures/ecritures.ts` (badge « répartition auto » optionnel)
