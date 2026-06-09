# TICKET-137 — Tests E2E Playwright Epic 5

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 10 — Qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / Tests E2E |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 129, 131, 132, 133, 134, 135, 136 |

## Contexte

Les tests E2E Playwright couvrent déjà les flux Epic 4 (`repartition-auto.spec.ts`). Ce ticket ajoute les specs Playwright pour les 4 nouveaux axes fonctionnels d'Epic 5.

## Objectif

Créer 4 fichiers de spec Playwright couvrant les flux critiques des nouvelles fonctionnalités.

## Critères d'acceptation

### `e2e/cloture-exercice.spec.ts`
- [ ] Naviguer vers `/exercices`
- [ ] Créer un exercice (2025, 01/01/2025, 31/12/2025)
- [ ] Ouvrir le wizard de clôture
- [ ] Vérifier l'affichage de la simulation (résultat net visible)
- [ ] Saisir "CLÔTURER 2025" dans le champ de confirmation
- [ ] Lancer la clôture et vérifier statut CLOS sur la liste
- [ ] Vérifier qu'un badge "CLOS" apparaît sur l'exercice

### `e2e/rapports-analytiques.spec.ts`
- [ ] Naviguer vers `/rapports-analytiques`
- [ ] Sélectionner une période et cliquer "Actualiser"
- [ ] Vérifier que le tableau P&L affiche des lignes
- [ ] Vérifier l'affichage du résultat net dans les cards
- [ ] Basculer sur l'onglet Balance analytique
- [ ] Vérifier l'indicateur d'équilibre
- [ ] Cliquer "Exporter" → vérifier qu'un téléchargement se déclenche

### `e2e/avoirs.spec.ts`
- [ ] Naviguer vers `/factures`
- [ ] Sur une facture EMISE : cliquer "Créer un avoir"
- [ ] Remplir le motif, ajuster les quantités
- [ ] Cliquer "Enregistrer et émettre"
- [ ] Vérifier la redirection ou le message de succès
- [ ] Naviguer vers `/avoirs` et vérifier que l'avoir EMIS apparaît
- [ ] Télécharger le PDF (vérifier que le download se déclenche)

### `e2e/relances.spec.ts`
- [ ] Naviguer vers `/relances`
- [ ] Vérifier qu'une facture en retard apparaît dans l'onglet "Factures en retard"
- [ ] Ouvrir la modale de relance
- [ ] Vérifier que le template Niveau 1 est pré-chargé
- [ ] Modifier l'email destinataire
- [ ] Cliquer "Envoyer" et vérifier le toast de succès
- [ ] Basculer sur l'onglet "Historique" et vérifier la relance ENVOYEE

- [ ] Tous les specs utilisent `page.waitForLoadState('networkidle')` pour les chargements API
- [ ] Fixtures : base de données peuplée avec les données démo du ticket 136
- [ ] Intégration CI : ajout des specs au pipeline GitHub Actions existant
- [ ] `npx playwright test e2e/cloture-exercice.spec.ts --reporter=list` : 0 échec

## Definition of Done

- 4 specs Playwright verts en CI
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `e2e/cloture-exercice.spec.ts` (nouveau)
- `e2e/rapports-analytiques.spec.ts` (nouveau)
- `e2e/avoirs.spec.ts` (nouveau)
- `e2e/relances.spec.ts` (nouveau)
- `.github/workflows/ci.yml` (ajout des nouveaux specs)
