# TICKET-148 — Cleanup subscriptions Angular — takeUntilDestroyed sur composants clés

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Frontend qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / Memory |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

L'audit a identifié des fuites mémoire dans les composants Angular suivants :
- `factures.ts` : 13+ appels `.subscribe()` sans `unsubscribe` (chargement tiers, TVA, comptes bancaires, exports, paiements, avoirs, etc.)
- `ecritures.ts` : 4 appels subscribe sans cleanup, dont 3 appels séquentiels dans `ngOnInit()`
- `exercices.ts` : 3+ subscribe sans cleanup (`previewCloture`, `executerCloture`, chargement exercices)
- `shell.ts` : `getMenu()` sans error handler ni unsubscribe

Conséquence : à chaque navigation (Angular SPA), les anciens composants sont détruits mais les observables continuent de tourner, envoyant des requêtes et modifiant des signals/variables de composants inexistants.

## Objectif

Appliquer le pattern `takeUntilDestroyed(destroyRef)` sur toutes les subscriptions des composants concernés. Ce pattern est la solution recommandée Angular 16+ pour les composants standalone.

## Critères d'acceptation

### factures.ts
- [ ] `private destroyRef = inject(DestroyRef)` ajouté
- [ ] Tous les `.subscribe(...)` convertis en `.pipe(takeUntilDestroyed(this.destroyRef)).subscribe(...)`
- [ ] Les 3 appels dans `ngOnInit()` (comptes, tiers, TVA) groupés en `forkJoin` (préfigure TICKET-149)

### ecritures.ts
- [ ] `destroyRef` injecté
- [ ] 4 subscriptions converties
- [ ] `ngOnInit()` utilise `forkJoin` pour les 3 chargements initiaux

### exercices.ts
- [ ] `destroyRef` injecté
- [ ] Toutes les subscriptions converties

### shell.ts
- [ ] `getMenu()` : ajout error handler + `takeUntilDestroyed`

### Validation
- [ ] Aucune erreur TypeScript (`ng build` passe)
- [ ] Tests Vitest existants toujours verts (5 tests frontend)
- [ ] Navigation rapide entre pages en dev ne génère pas d'erreurs console "cannot read property of undefined"

## Definition of Done

- Zéro subscription non gérée dans les 4 composants listés
- Aucune régression fonctionnelle

## Fichiers impactés

- `frontend/src/app/pages/factures/factures.ts`
- `frontend/src/app/pages/ecritures/ecritures.ts`
- `frontend/src/app/pages/exercices/exercices.ts`
- `frontend/src/app/layout/shell.ts`
