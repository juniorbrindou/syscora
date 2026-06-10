# TICKET-137 — Tests E2E Playwright Epic 5

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 10 — Qualité |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Frontend / Tests E2E |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 129, 131, 132, 133, 134, 135, 136 |

## Contexte

Les tests E2E Playwright couvrent déjà les flux Epic 4 (`repartition-auto.spec.ts`). Ce ticket ajoute les specs Playwright pour les 4 nouveaux axes fonctionnels d'Epic 5.

## Objectif

Créer 4 fichiers de spec Playwright couvrant les flux critiques des nouvelles fonctionnalités.

## Critères d'acceptation

### `e2e/cloture-exercice.spec.ts`
- [x] Naviguer vers `/exercices`
- [x] Créer un exercice (année aléatoire — 2025 existe déjà via le seed démo, contrainte d'unicité)
- [x] Ouvrir le wizard de clôture
- [x] Vérifier l'affichage de la simulation (résultat net visible)
- [x] Saisir "CLÔTURER {annee}" dans le champ de confirmation
- [x] Lancer la clôture et vérifier statut CLOS sur la liste
- [x] Vérifier qu'un badge "Clos" apparaît sur l'exercice

### `e2e/rapports-analytiques.spec.ts`
- [x] Naviguer vers `/rapports-analytiques`
- [x] Sélectionner une période et cliquer "Actualiser"
- [x] Vérifier que le tableau P&L affiche des lignes
- [x] Vérifier l'affichage du résultat net dans les cards
- [x] Basculer sur l'onglet Balance analytique
- [x] Vérifier l'indicateur d'équilibre
- [x] Cliquer "Exporter" → vérifier qu'un téléchargement se déclenche

### `e2e/avoirs.spec.ts`
- [x] Naviguer vers `/factures`
- [x] Sur une facture EMISE : cliquer "Créer un avoir"
- [x] Remplir le motif, ajuster les quantités
- [x] Cliquer "Enregistrer et émettre"
- [x] Vérifier la redirection ou le message de succès
- [x] Naviguer vers `/avoirs` et vérifier que l'avoir EMIS apparaît
- [x] Télécharger le PDF (vérifier que le download se déclenche)

### `e2e/relances.spec.ts`
- [x] Naviguer vers `/relances`
- [x] Vérifier qu'une facture en retard apparaît dans l'onglet "Factures en retard"
- [x] Ouvrir la modale de relance
- [x] Vérifier que le template Niveau 1 est pré-chargé
- [x] Modifier l'email destinataire
- [x] Cliquer "Envoyer" et vérifier le toast de succès
- [x] Basculer sur l'onglet "Historique" et vérifier la relance tracée (statut ECHEC en E2E : SMTP factice, pas de serveur mail réel)

- [x] Tous les specs utilisent `page.waitForLoadState('networkidle')` pour les chargements API
- [x] Fixtures : base de données peuplée avec les données démo du ticket 136 (`SEED_DEMO_DATA=true`)
- [x] Intégration CI : `npm run e2e:ci` exécute tout `e2e/` — les nouveaux specs sont pris en charge sans modification du workflow
- [x] `npx playwright test e2e/cloture-exercice.spec.ts --reporter=list` : 0 échec

> **Bugs corrigés découverts par ces specs :**
> - `/api/auth/login` et `/api/auth/me` ne renvoyaient jamais `permissions` → tous les `canWrite()` du frontend étaient inopérants
> - `preview_cloture` / `executer_cloture` plantaient en 500 sur un exercice sans écritures (`sum()` de dict vide → `int.quantize`)
>
> Les 7 échecs `multitenant.spec.ts` en local sont environnementaux (seed master « Cabinet Dupont » absent hors CI) — pré-existants, hors périmètre Epic 5.

## Definition of Done

- 4 specs Playwright verts en CI
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `e2e/cloture-exercice.spec.ts` (nouveau)
- `e2e/rapports-analytiques.spec.ts` (nouveau)
- `e2e/avoirs.spec.ts` (nouveau)
- `e2e/relances.spec.ts` (nouveau)
- `.github/workflows/ci.yml` (ajout des nouveaux specs)
