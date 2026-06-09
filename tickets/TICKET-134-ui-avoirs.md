# TICKET-134 — UI avoirs : création depuis facture + liste

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 9 — Frontend avoirs |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / UI |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 126, 130 |

## Contexte

L'API avoirs (ticket 126) est opérationnelle. Ce ticket crée l'UI pour créer un avoir depuis une facture, l'émettre, télécharger le PDF, et consulter la liste complète des avoirs.

## Objectif

Ajouter une page `/avoirs` et intégrer la création d'avoir directement depuis la fiche facture.

## Critères d'acceptation

### Interfaces TS supplémentaires dans `models/index.ts`
- [ ] `Avoir`, `LigneAvoir`, `AvoirCreate`, `AvoirStatut` (types TypeScript)
- [ ] Méthodes dans `api.service.ts` :
  - `getAvoirs(params?)`, `getAvoir(id)`, `createAvoir(data)`, `updateAvoir(id, data)`, `deleteAvoir(id)`, `emettreAvoir(id)`, `annulerAvoir(id)`, `getPdfAvoir(id)`, `getAvoirsParFacure(factureId)`

### Page `/avoirs` (liste)
- [ ] Route lazy-loadée dans `app.routes.ts`
- [ ] Lien sidebar (section Facturation, sous "Factures")
- [ ] Tableau : Numéro avoir, Date, Facture d'origine, Tiers, Montant TTC, Statut (badge), Actions
- [ ] Badges statut : BROUILLON (gris), EMIS (vert), ANNULE (rouge barré)
- [ ] Filtres : tiers, statut, période
- [ ] Actions par ligne : Voir, Émettre (si BROUILLON), Télécharger PDF (si EMIS), Annuler (si EMIS)

### Création d'avoir depuis la page `/factures`
- [ ] Sur chaque facture EMISE ou PAYEE : bouton "Créer un avoir"
- [ ] Modale de création avec :
  - Numéro de la facture d'origine (affiché, non modifiable)
  - Champ "Motif" (texte libre, requis)
  - Champ "Date de l'avoir" (date, défaut aujourd'hui)
  - Tableau de lignes d'avoir (pré-rempli avec les lignes de la facture d'origine) :
    - Description, Quantité, Prix unitaire HT, Taux TVA (lecture)
    - Case à cocher par ligne pour inclure/exclure
    - Quantité modifiable (< ou = à la ligne d'origine)
  - Récapitulatif HT, TVA, TTC calculé en temps réel
  - Boutons : "Enregistrer en brouillon" | "Enregistrer et émettre"
- [ ] Validation : montant TTC ≤ montant TTC facture d'origine (message d'erreur sinon)
- [ ] Lien "Voir les avoirs" sur la fiche facture si des avoirs existent

### Détail avoir (modale ou page dédiée)
- [ ] Toutes les infos de l'avoir + lignes
- [ ] Bouton PDF (téléchargement)
- [ ] Bouton "Émettre" si BROUILLON
- [ ] Bouton "Annuler" si EMIS avec confirmation

- [ ] Responsive (tablette minimum)

## Definition of Done

- Cycle complet : créer → émettre → PDF téléchargeable
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/pages/avoirs/avoirs.ts` (nouveau)
- `frontend/src/app/pages/avoirs/avoirs.html` (nouveau)
- `frontend/src/app/pages/avoirs/avoirs.css` (nouveau)
- `frontend/src/app/pages/factures/factures.ts` (ajout bouton + modale)
- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/layout/shell.ts`
