# TICKET-058 — UI répartitions écritures analytiques

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Analytique |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-057](./TICKET-057-ui-crud-sections-analytiques.md) · `router_analytique.py` |

## Contexte

Les répartitions analytiques ventilent une écriture analytique sur plusieurs axes/sections en pourcentages (`POST /api/repartitions`, modèles `RepartitionAnalytique`, `LigneRepartition`). Aucune UI ne permet de saisir ou visualiser ces ventilations.

## Objectif

Interface de gestion des répartitions sur une écriture analytique : lignes axe/section/pourcentage, total 100 %, validation temps réel.

## Critères d'acceptation

- [ ] Accès depuis liste écritures analytiques (action « Répartir »)
- [ ] Saisie multi-lignes : axe, section (optionnelle), pourcentage
- [ ] Validation UI : somme = 100 % avant envoi
- [ ] Affichage répartition existante en lecture
- [ ] Modification / recréation selon règles API (unique par ecriture_id)
- [ ] Messages erreur backend (pourcentage invalide, axe inconnu)

## Definition of Done

- Scénario : écriture 1000 € répartie 60/40 sur 2 axes

## Fichiers impactés

- `frontend/src/app/pages/ecritures/` ou composant modal répartition
- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
