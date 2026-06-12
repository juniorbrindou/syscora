# TICKET-167 — UI devis — liste, formulaire, workflow, PDF, conversion

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Frontend |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / Facturation |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 165, 166 |

## Contexte

Le backend devis (159/160) expose le CRUD, le workflow, le PDF et la conversion. L'UI doit reprendre les patterns éprouvés de `/factures` : orchestrateur léger + composants standalone extraits (leçon du TICKET-150 — ne pas recréer un monolithe de 1 200 lignes).

## Objectif

Page `/devis` complète : liste filtrée, création/édition, transitions de statut, téléchargement PDF, conversion en facture.

## Découpage composants (dès le départ)

```
pages/devis/
├── devis.ts|html|css           # orchestrateur : liste, pagination, filtres, actions
├── devis.spec.ts
└── components/
    └── devis-form/
        ├── devis-form.ts|html|css|spec.ts   # création/édition + picker articles (166)
```

## Fonctionnalités

- **Liste** : paginée, filtres statut (badges cliquables, pattern TICKET-116) + tiers + recherche numéro ; colonnes numéro, tiers, date, validité, total TTC, statut
- **Badges statut** : BROUILLON gris, ENVOYE bleu, ACCEPTE vert, REFUSE rouge, EXPIRE orange, CONVERTI violet
- **Formulaire** : tiers (select + création rapide comme facture-form), dates devis/validité, lignes avec picker articles, totaux dynamiques (getters, pattern TICKET-150), notes
- **Actions par statut** :
  - BROUILLON → Modifier, Supprimer (confirmation), Envoyer
  - ENVOYE → Accepter, Refuser, PDF
  - ACCEPTE → Convertir en facture, PDF
  - CONVERTI → lien vers la facture (`/factures` filtrée), PDF
  - EXPIRE/REFUSE → PDF seulement
- **Conversion** : confirmation, puis message succès avec lien « Voir la facture »

## Critères d'acceptation

- [ ] Route `/devis` lazy-loadée + `authGuard`
- [ ] Workflow complet jouable depuis l'UI sans toucher Swagger
- [ ] Modification interdite hors BROUILLON (boutons masqués + erreur API gérée proprement)
- [ ] Téléchargement PDF (Blob, pattern facture)
- [ ] Erreurs affichées via `getApiErrorMessage` — jamais de code brut
- [ ] `takeUntilDestroyed(destroyRef)` partout, `forkJoin` pour les données initiales (tiers, articles, TVA)
- [ ] Specs : devis.spec.ts (liste + transitions, 4 cas min.) et devis-form.spec.ts (totaux + validation, 3 cas min.)
- [ ] `npm run build` et `npm test` verts

## Definition of Done

- Démo bout en bout : créer → envoyer → accepter → convertir → retrouver la facture BROUILLON

## Fichiers impactés

- `frontend/src/app/pages/devis/**` (créer)
- `frontend/src/app/app.routes.ts`
