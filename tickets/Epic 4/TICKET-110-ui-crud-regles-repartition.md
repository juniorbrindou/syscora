# TICKET-110 — UI CRUD règles de répartition automatique

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 3 — Frontend UI |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / Analytique |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-109 |

## Contexte

Les comptables paramètrent les règles avant exécution. Aujourd'hui aucune UI pour les règles automatiques (seulement répartition manuelle par écriture).

## Objectif

Page `/analytique/regles-repartition` :

- Liste règles (libellé, type clé, axe, actif, dernière exécution)
- Formulaire création/édition : libellé, type, axe cible, lignes (section/axe/pourcentage ou poids)
- Validation temps réel somme = 100 % (type FIXE)
- Actions : activer/désactiver, dupliquer, supprimer
- Entrée menu sidebar sous « Analytique »

## Critères d'acceptation

- [ ] Route lazy-loadée + guard `authGuard`
- [ ] Permission UI : masquer boutons write si rôle lecture seule
- [ ] Empty state si aucune règle
- [ ] Cohérence visuelle pages `sections` / `ecritures` existantes
- [ ] i18n labels français

## Definition of Done

- Scénario manuel : créer règle 70/30, sauvegarder, réouvrir en édition

## Fichiers impactés

- `frontend/src/app/pages/regles-repartition/` (nouveau)
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/layout/shell.ts` ou `router_menu` backend si menu dynamique
