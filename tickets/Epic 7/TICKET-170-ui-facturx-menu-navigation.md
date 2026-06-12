# TICKET-170 — UI Factur-X + champs légaux tiers + menu navigation

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Frontend |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / E-invoicing |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 165, 167, 168 |

## Contexte

Le backend Factur-X (164) expose la génération et la vérification de conformité. Il faut exposer ces actions sur les factures, compléter le formulaire tiers avec les champs légaux, et raccorder les 3 nouvelles pages au menu de navigation (router backend `routers/ui/menu.py` + sidebar `layout/shell.ts`).

## Objectif

1. Bouton « Factur-X » sur les factures émises avec pré-contrôle de conformité
2. Champs `tva_intracom` + `code_pays` sur le formulaire tiers
3. Entrées de menu : Devis, Articles, Factures récurrentes

## Fonctionnalités

- **Factures** : sur chaque facture VENTE au statut EMISE/PAYEE, bouton « Factur-X » →
  1. appel `verifierFacturX(id)` ;
  2. si `conforme` → téléchargement du PDF/A-3 ;
  3. sinon → modale listant les `champs_manquants` en français avec lien direct vers la fiche tiers ou les paramètres société à compléter
- **Tiers** : formulaire enrichi de « N° TVA intracommunautaire » et « Pays » (défaut FR) ; affichés sur la fiche
- **Menu** : section Facturation complétée — Devis (`/devis`), Articles (`/articles`), Factures récurrentes (`/factures-recurrentes`) avec permissions associées (`devis.read`, `articles.read`, `factures.read`) dans `routers/ui/menu.py`

## Critères d'acceptation

- [ ] Facture non conforme → modale claire, aucun téléchargement déclenché
- [ ] Facture conforme → fichier `.pdf` téléchargé, nommé `facturx-{numero}.pdf`
- [ ] Bouton absent sur BROUILLON, ANNULEE et factures ACHAT
- [ ] `tva_intracom` saisissable/modifiable sur les tiers, persisté
- [ ] Les 3 nouvelles entrées apparaissent dans la sidebar selon les permissions de l'utilisateur connecté
- [ ] Specs : 3 cas min. (conforme, non conforme, visibilité bouton)
- [ ] `npm run build` et `npm test` verts

## Definition of Done

- Démo : compléter les champs légaux d'un tiers, émettre une facture, télécharger son Factur-X

## Fichiers impactés

- `frontend/src/app/pages/factures/factures.ts|html`
- `frontend/src/app/pages/tiers/**`
- `frontend/src/app/layout/shell.ts` (si entrées statiques)
- `backend/routers/ui/menu.py`
