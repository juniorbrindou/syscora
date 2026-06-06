# TICKET-111 — UI simulation preview répartition auto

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
| **Dépendances** | TICKET-110, TICKET-107 |

## Contexte

Avant exécution irreversible, l'utilisateur doit prévisualiser les écritures impactées et les montants ventilés.

## Objectif

Modal ou page « Simuler » depuis la liste règles :

- Sélecteur période / plage dates
- Bouton « Lancer simulation » → appel `simulerRepartition`
- Tableau preview : écriture source, montant, lignes cibles (axe/section/montant)
- Bandeau warnings (écritures ignorées, période clôturée, déjà réparties)
- Total montants = total sources (contrôle visuel)

## Critères d'acceptation

- [ ] Aucune écriture créée en base après simulation
- [ ] Loading / error states
- [ ] Export CSV optionnel preview (bonus P3 — hors scope si retard)
- [ ] Bouton « Confirmer exécution » redirige vers TICKET-112 flow

## Definition of Done

- Simulation règle demo seed → ≥ 1 écriture dans preview

## Fichiers impactés

- `frontend/src/app/pages/regles-repartition/simulation-panel.ts` (ou composant modal)
- `frontend/src/app/services/api.service.ts`
