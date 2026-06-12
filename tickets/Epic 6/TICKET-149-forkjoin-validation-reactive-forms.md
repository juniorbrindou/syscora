# TICKET-149 — forkJoin + validation reactive forms (écritures & factures)

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Frontend qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / UX |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 148 |

## Contexte

Deux problèmes liés à la qualité de l'expérience utilisateur et à la robustesse des formulaires :

1. **Appels API séquentiels inutiles** : `ecritures.ts` lance 3 subscribes successifs dans `ngOnInit()` (comptes, axes, sections). Chaque appel attend le précédent, ajoutant 300–600ms de latence inutile. Sur un réseau lent, la page met 1–2 secondes à être utilisable.

2. **Validation côté client absente** : Les formulaires de création d'écriture et de facture n'ont pas de validation Angular (`Validators`). Les erreurs ne sont détectées qu'au moment de l'appel API (après soumission) — mauvaise UX.

Problèmes secondaires identifiés :
- `openPaiementModal()` et `openForm()` rechargent `tauxTVA` et `comptesBancaires` à chaque ouverture
- `Number(v.compte_id)` peut retourner `NaN` si le champ est vide

## Objectif

Paralléliser les chargements initiaux avec `forkJoin` et ajouter une validation côté client basique sur les formulaires critiques.

## Critères d'acceptation

### forkJoin — ecritures.ts
- [ ] `ngOnInit()` utilise `forkJoin([getComptes(), getAxes(), getSections()])` avec un seul subscribe
- [ ] Spinner affiché pendant le chargement (`loading = signal(true)`)
- [ ] En cas d'erreur sur l'un des 3 appels, message affiché et composant dégradé gracieusement

### forkJoin — factures.ts
- [ ] `ngOnInit()` charge tiers + TVA + comptesBancaires en `forkJoin`
- [ ] `openForm()` et `openPaiementModal()` n'émettent plus de requêtes (données déjà chargées)

### Validation — écritures
- [ ] Champ `montant` : `Validators.required`, `Validators.min(0.01)`, regex 2 décimales
- [ ] Champ `compte_id` : `Validators.required`, valeur doit être un entier positif
- [ ] Champ `axe_id` : `Validators.required`
- [ ] Message d'erreur inline affiché sous chaque champ invalide
- [ ] Bouton "Enregistrer" désactivé si form invalide

### Validation — lignes facture
- [ ] `prix_unitaire_ht` : `Validators.required`, `Validators.min(0)`
- [ ] `quantite` : `Validators.required`, `Validators.min(0.001)`
- [ ] `designation` : `Validators.required`, `Validators.minLength(2)`
- [ ] Guard `if (!v.compte_id || !v.axe_id) return;` pour prévenir NaN

### Tests
- [ ] Vitest : `ecritures.spec.ts` — vérifier que ngOnInit émet un seul appel HTTP par endpoint
- [ ] Vitest : form invalide → submit disabled

## Definition of Done

- Chargements initiaux parallèles (gain ≥ 200ms mesuré en dev tools)
- Validation inline sur les 2 formulaires principaux
- Aucun NaN possible dans les payloads API

## Fichiers impactés

- `frontend/src/app/pages/ecritures/ecritures.ts`
- `frontend/src/app/pages/ecritures/ecritures.html` (si fichier externe)
- `frontend/src/app/pages/factures/factures.ts`
