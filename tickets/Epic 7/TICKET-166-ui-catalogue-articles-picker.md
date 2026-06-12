# TICKET-166 — UI catalogue articles + picker dans le formulaire facture

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Frontend |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / Facturation |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 165 |

## Contexte

Le catalogue articles (158) doit être administrable et utilisable à la saisie : sélectionner un article dans une ligne de facture préremplit désignation, prix unitaire HT et taux de TVA. Le formulaire facture vient d'être extrait en composant standalone `facture-form` (TICKET-150).

## Objectif

1. Page `/articles` : CRUD complet du catalogue
2. Picker article dans `facture-form` (et réutilisable pour le devis en 167)

## Page `/articles`

- Composant standalone lazy-loadé, route protégée `authGuard`
- Liste paginée avec recherche (code/désignation), filtres type et actif, badges PRODUIT/SERVICE
- Modale création/édition : code, désignation, description, type, prix HT, taux TVA (select), compte de produit (select comptes classe 7), actif
- Désactivation au lieu de suppression si l'API répond que l'article est référencé
- `takeUntilDestroyed(destroyRef)` sur toutes les subscriptions, erreurs via `getApiErrorMessage`

## Picker dans `facture-form`

- Chaque ligne gagne un select/autocomplete « Article » optionnel en tête de ligne
- Sélection → préremplit `designation`, `prix_unitaire_ht`, `taux_tva_id` (modifiables ensuite)
- La ligne reste saisissable à la main sans article (champ facultatif)
- Les articles actifs sont chargés via `@Input() articles: Article[]` passé par l'orchestrateur `factures.ts` (chargé dans le `forkJoin` du `ngOnInit`)

## Critères d'acceptation

- [ ] Route `/articles` lazy-loadée déclarée dans `app.routes.ts`
- [ ] CRUD complet fonctionnel avec messages de succès/erreur français
- [ ] Sélection d'un article dans une ligne de facture → champs préremplis, totaux recalculés
- [ ] Création d'une facture mixte (lignes avec et sans article) OK
- [ ] Tests spec : composant articles (3 cas min.) + picker dans facture-form.spec.ts (2 cas)
- [ ] `npm run build` et `npm test` verts

## Definition of Done

- Démo : créer un article, créer une facture en le sélectionnant, vérifier les montants

## Fichiers impactés

- `frontend/src/app/pages/articles/articles.ts|html|css|spec.ts` (créer)
- `frontend/src/app/pages/factures/components/facture-form/facture-form.ts`
- `frontend/src/app/pages/factures/factures.ts` (forkJoin + @Input)
- `frontend/src/app/app.routes.ts`
