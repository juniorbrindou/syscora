# TICKET-169 — UI pièces jointes — composant partagé + intégrations

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Frontend |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / GED |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 165, 167 |

## Contexte

L'API pièces jointes (163) est polymorphe (FACTURE, ECRITURE_GL, DEVIS, AVOIR). Côté UI, un composant unique réutilisable s'impose — même esprit que `ExportButtonComponent` (Epic 5).

## Objectif

Créer `PiecesJointesComponent` standalone et l'intégrer dans factures, écritures GL, devis et avoirs.

## Composant partagé

```
shared/pieces-jointes/
├── pieces-jointes.ts|html|css|spec.ts
```

- `@Input({ required: true }) entiteType!: 'FACTURE' | 'ECRITURE_GL' | 'DEVIS' | 'AVOIR'`
- `@Input({ required: true }) entiteId!: number`
- `@Input() readonly = false` (masque upload/suppression si l'utilisateur n'a pas l'écriture)
- Zone d'upload : input file + drag & drop, indication des formats acceptés et de la taille max (10 Mo)
- Liste : icône par type MIME, nom original, taille lisible (Ko/Mo), date, auteur ; actions télécharger / supprimer (confirmation)
- Upload avec barre de progression (`HttpEventType.UploadProgress`)
- Erreurs API (413, 422…) affichées via `getApiErrorMessage` — messages français du backend

## Intégrations

| Page | Emplacement |
|---|---|
| `/factures` | volet détail / modale facture |
| `/devis` | formulaire/détail devis (167) |
| `/avoirs` | détail avoir |
| `/ecritures` (GL) | détail écriture |

## Critères d'acceptation

- [ ] Upload, liste, téléchargement, suppression fonctionnels sur les 4 entités
- [ ] Fichier > 10 Mo ou extension interdite → message d'erreur français clair, pas de crash
- [ ] Téléchargement via Blob avec le nom original restitué
- [ ] `takeUntilDestroyed(destroyRef)`, état de chargement visible
- [ ] Specs : 4 cas min. (liste, upload OK, upload refusé, suppression)
- [ ] `npm run build` et `npm test` verts

## Definition of Done

- Démo : attacher un PDF à une facture, le retélécharger, le supprimer ; idem sur une écriture GL

## Fichiers impactés

- `frontend/src/app/shared/pieces-jointes/**` (créer)
- `frontend/src/app/pages/factures/**` (intégration)
- `frontend/src/app/pages/devis/**` (intégration)
- `frontend/src/app/pages/avoirs/**` (intégration)
- `frontend/src/app/pages/ecritures/**` (intégration)
