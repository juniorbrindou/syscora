# TICKET-038 — Type facture en onglets segmentés (formulaire création)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P3 — Amélioration |
| **Statut** | terminé |
| **Module** | Facturation |
| **Effort estimé** | S (0,5–1 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-014 (PDF factures) — aucune hard |

## Contexte

Dans le modal **Nouvelle facture** (`frontend/src/app/pages/factures/factures.ts`), le type de facture (**Vente** / **Achat**, valeurs API `VENTE` | `ACHAT`) est saisi via un `<select>` classique :

```html
<select class="form-control" [(ngModel)]="form.type">
  <option value="VENTE">Vente</option>
  <option value="ACHAT">Achat</option>
</select>
```

Dans le **tableau** des factures, le même type est déjà affiché sous forme de **badges colorés** (`.badge--vente`, `.badge--achat`). L'expérience de saisie et de consultation n'est pas cohérente.

## Problème / demande produit

Remplacer le `<select>` par un **contrôle à onglets segmentés** (toggle pills) : l'utilisateur choisit explicitement **Vente** ou **Achat** en cliquant sur l'option correspondante, visuellement alignée sur les badges du tableau (couleurs bleu / ambre existantes).

> Ce n'est **pas** un simple badge passif en lecture seule : ce sont des **onglets sélectionnables** (un seul actif à la fois), avec état actif/inactif clairement visible.

## Objectif

- UX plus claire et cohérente avec la liste des factures.
- Sélection du type en un clic, sans menu déroulant.
- Conserver la liaison `form.type` (`VENTE` | `ACHAT`) et le comportement métier existant (numérotation, émission GL, filtre tiers, etc.).

## Spécification UI

### Composant attendu

Segmented control horizontal à 2 options :

| Option | Valeur | Label affiché | Style (base) |
|---|---|---|---|
| Vente | `VENTE` | Vente | `.badge--vente` (bleu) |
| Achat | `ACHAT` | Achat | `.badge--achat` (ambre) |

### États visuels

- **Sélectionné** : fond plein + contraste fort (réutiliser les couleurs badge existantes), bordure ou ring discret.
- **Non sélectionné** : variante atténuée (outline / fond transparent) mais cliquable.
- **Focus clavier** : outline accessible visible sur l'option focus.
- **Hover** : feedback léger sur l'option inactive.

### Accessibilité

- Conteneur `role="tablist"` ou `role="group"` avec `aria-label="Type de facture"`.
- Chaque option : `role="tab"` ou `role="radio"` + `aria-selected` / `aria-checked`.
- Navigation clavier : flèches gauche/droite + Entrée/Espace (pattern tabs ou radiogroup).

### Emplacement

- Remplacer le bloc `form-group` « Type * » dans le modal « Nouvelle facture » (ligne 1, avant le sélecteur Tiers).
- Conserver le label « Type * » au-dessus ou intégré au groupe d'onglets.

## Critères d'acceptation

- [ ] Le `<select>` type est supprimé du modal de création.
- [ ] Deux onglets/pills **Vente** et **Achat** permettent de définir `form.type`.
- [ ] Par défaut à l'ouverture : `VENTE` (comportement actuel `emptyForm()`).
- [ ] L'option active reprend les couleurs `.badge--vente` / `.badge--achat` du tableau.
- [ ] Un seul type sélectionnable à la fois ; clic sur l'autre option bascule la sélection.
- [ ] La création de facture (`POST`) envoie toujours `type: 'VENTE' | 'ACHAT'` correctement.
- [ ] Pas de régression sur le filtrage des tiers (`tiersOptions`) si lié au type (vérifier / adapter si filtre par type client/fournisseur prévu).
- [ ] Rendu correct en thème clair et sombre (variables CSS existantes).
- [ ] Zone cliquable confortable (hauteur ≥ 36 px, gap entre pills).

## Hors périmètre

- Modification de l'affichage type dans le **tableau** liste (déjà en badge).
- Formulaire « Nouveau tiers » embarqué (select type CLIENT/FOURNISSEUR — ticket séparé si besoin).
- Édition d'une facture existante (modal création uniquement pour ce ticket).

## Definition of Done

- Implémentation dans `factures.ts` (+ styles locaux ou composant réutilisable si pertinent).
- Test manuel : créer une facture Vente et une facture Achat, vérifier numéro/type en liste.
- Ticket marqué `terminé` et archivé dans `tickets/Epic 1/` après validation.

## Fichiers impactés

- `frontend/src/app/pages/factures/factures.ts` (template + styles inline)
- (Optionnel) `frontend/src/app/components/ui/segmented-control.ts` si extraction pour réutilisation
