# TICKET-150 — Refactor factures.ts — extraction modales en composants standalone

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Frontend qualité |
| **Priorité** | P3 |
| **Statut** | ouvert |
| **Module** | Frontend / Architecture |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 148, 149 |

## Contexte

`factures.ts` est un composant monolithique de 1200+ lignes intégrant 5 modales/formulaires distincts :
1. **Création/édition facture** (lignes, calcul TTC, tiers, TVA)
2. **Création avoir** (depuis une facture émise)
3. **Enregistrement paiement** (comptes bancaires, montant partiel)
4. **Export** (bouton ExportButtonComponent déjà extrait)
5. **Aperçu PDF** (iframe ou lien)

Ce monolithe est impossible à tester unitairement, difficile à maintenir et bloque la réutilisation des modales (ex. : la modale avoir est aussi utile depuis la page `/avoirs`).

## Objectif

Extraire les 3 modales principales en composants standalone réutilisables, en conservant la page `factures.ts` comme orchestrateur léger (max 300 lignes).

## Architecture cible

```
pages/factures/
├── factures.ts               ← orchestrateur (~250 lignes)
├── factures.html             ← template liste + intégration modales
├── components/
│   ├── facture-form/
│   │   ├── facture-form.ts   ← création/édition + lignes + calculs
│   │   └── facture-form.html
│   ├── avoir-modal/
│   │   ├── avoir-modal.ts    ← création avoir depuis facture
│   │   └── avoir-modal.html
│   └── paiement-modal/
│       ├── paiement-modal.ts ← enregistrement paiement
│       └── paiement-modal.html
```

## Critères d'acceptation

### facture-form
- [ ] Composant `FactureFormComponent` standalone avec `@Input() facture?: Facture` et `@Output() saved = EventEmitter<Facture>()`
- [ ] Calculs TTC délégués à une méthode privée dans le composant
- [ ] Validation des lignes intégrée (issue de TICKET-149)

### avoir-modal
- [ ] Composant `AvoirModalComponent` standalone avec `@Input() facture: Facture` et `@Output() avoirCree = EventEmitter<Avoir>()`
- [ ] Réutilisable depuis `avoirs.ts` (page `/avoirs`)

### paiement-modal
- [ ] Composant `PaiementModalComponent` standalone avec `@Input() facture: Facture` et `@Output() paiementSaved = EventEmitter<void>()`

### factures.ts (orchestrateur)
- [ ] Ne contient plus de logique métier inline — délègue aux sous-composants
- [ ] ≤ 300 lignes

### Tests
- [ ] `facture-form.spec.ts` : test calcul TTC
- [ ] `avoir-modal.spec.ts` : test validation montant ≤ TTC facture
- [ ] Tests Vitest existants toujours verts

## Definition of Done

- 3 composants extraits + testés
- `factures.ts` ≤ 300 lignes
- Les sous-composants sont réutilisables indépendamment
- `ng build` passe sans erreurs

## Fichiers impactés

- `frontend/src/app/pages/factures/factures.ts` (refactor)
- `frontend/src/app/pages/factures/components/facture-form/facture-form.ts` (créer)
- `frontend/src/app/pages/factures/components/avoir-modal/avoir-modal.ts` (créer)
- `frontend/src/app/pages/factures/components/paiement-modal/paiement-modal.ts` (créer)
- `frontend/src/app/pages/avoirs/avoirs.ts` (intégrer AvoirModalComponent)
