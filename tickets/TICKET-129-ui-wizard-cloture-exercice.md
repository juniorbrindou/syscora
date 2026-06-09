# TICKET-129 — UI wizard clôture d'exercice

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 6 — Frontend clôture |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / UI |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 128 |

## Contexte

La clôture d'exercice est une opération critique et irréversible. L'UI doit guider l'utilisateur pas à pas (wizard), afficher une simulation du résultat avant toute persistance, demander une confirmation explicite, et verrouiller l'interface pendant l'opération.

## Objectif

Créer la page `/exercices` (liste + CRUD) et le wizard de clôture (modal multi-étapes).

## Critères d'acceptation

### Page `/exercices` (liste)
- [ ] Route lazy-loadée : `{ path: 'exercices', ... }` dans `app.routes.ts`
- [ ] Lien dans la sidebar (section Admin, visible admin + comptable)
- [ ] Tableau des exercices : Année, Période (du…au), Statut (badge coloré), Résultat net, Actions
- [ ] Badge statut : OUVERT (bleu), EN_COURS_CLOTURE (orange clignotant), CLOS (gris)
- [ ] Bouton "Créer un exercice" → formulaire inline ou modale (champs : année, date_debut, date_fin)
- [ ] Bouton "Clôturer" sur chaque exercice OUVERT → ouvre le wizard

### Wizard clôture (modale 3 étapes)

**Étape 1 — Vérification préalable**
- Appel `previewCloture(id)` au chargement
- Affiche : résultat net simulé, total charges, total produits, nombre d'écritures
- Affiche les `warnings` en bandeaux orange (ex. "3 périodes non closes")
- Si warnings bloquants : bouton "Lancer la clôture" désactivé avec message explicatif
- Si OK : bouton "Continuer" actif

**Étape 2 — Confirmation**
- Résumé : exercice concerné, résultat net, action irréversible
- Champ texte : l'utilisateur doit taper `"CLÔTURER {annee}"` pour confirmer
- Bouton "Lancer la clôture" actif uniquement si le texte correspond
- Mention en rouge : "Cette action est irréversible. Les écritures générées seront verrouillées."

**Étape 3 — Résultat**
- Spinner pendant l'appel `executerCloture(id)`
- En cas de succès : icône verte, message "Exercice {annee} clos avec succès", résultat net affiché
- En cas d'erreur : message d'erreur clair (ex. "Des périodes sont encore ouvertes"), bouton "Retour"
- Bouton "Fermer" → actualise la liste

- [ ] Page responsive (mobile minimum 375px)
- [ ] Pas de navigation possible pendant l'étape 3 (spinner actif)
- [ ] Toasts de succès/erreur standards (même pattern que le reste de l'app)

## Definition of Done

- Wizard complet testable manuellement de bout en bout
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/pages/exercices/exercices.ts` (nouveau)
- `frontend/src/app/pages/exercices/exercices.html` (nouveau)
- `frontend/src/app/pages/exercices/exercices.css` (nouveau)
- `frontend/src/app/layout/shell.ts` (ajout lien sidebar)
- `frontend/src/app/app.routes.ts`
