# TICKET-039 — Dropdown TVA des lignes facture : layout cassé et scroll parasite

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Facturation |
| **Effort estimé** | S (0,5–1 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | — (composant partagé `searchable-select`) |

## Contexte

Dans le modal **Nouvelle facture** (`frontend/src/app/pages/factures/factures.ts`), la section **Lignes de facturation** permet de saisir pour chaque ligne : désignation, quantité, prix unitaire HT et **taux de TVA**.

Le champ TVA utilise le composant partagé `app-searchable-select` (`frontend/src/app/components/ui/searchable-select.ts`), intégré dans une cellule `<td>` du tableau `.lignes-table`.

## Problème signalé

Lors de l'ouverture du sélecteur TVA (dépliage / dropdown) :

1. **La liste des taux de TVA ne s'affiche pas correctement au-dessus du contenu** — le panneau s'ouvre vers le bas (`top: calc(100% + 4px)`) et est **coupé ou masqué** par les conteneurs parents.
2. **La mise en page est dégradée** — la zone lignes devient illisible, l'utilisateur perd le contexte de saisie.
3. **Un scrollbar parasite apparaît** sur la zone `.lignes-table-wrapper`, très étroite, alors que le modal possède déjà son propre scroll (`modal-body { overflow-y: auto }`).

## Analyse technique (causes probables)

| Élément | Comportement actuel | Impact |
|---|---|---|
| `.lignes-table-wrapper` | `overflow-x: auto` | Crée un contexte de défilement ; le dropdown en `position: absolute` peut être **clipé** ou forcer un scroll interne. |
| `.modal-body` | `overflow-y: auto`, `max-height` implicite via modal 92vh | Double scroll (modal + wrapper lignes). |
| `.ss-dropdown` | `position: absolute`, ouverture **vers le bas** uniquement | Dans une ligne basse du tableau ou proche du bas du modal, la liste sort de la zone visible. |
| `z-index: 300` | Relatif au wrapper | Insuffisant si un ancêtre clippe (`overflow: hidden/auto`). |
| Cellule `.col-tva` | `width: 140px` | Espace contraint ; dropdown étroit, UX dégradée. |

## Objectif

Permettre la sélection d'un taux de TVA sur une ligne de facture **sans dégrader la mise en page** : liste visible, lisible, sans scrollbar intempestive sur le sous-bloc lignes.

## Piste de correction recommandée

### Option A — Composant `searchable-select` (préférée, bénéfice transversal)

- Détecter l'espace disponible (viewport / modal) et **basculer en drop-up** si place insuffisante en dessous.
- Rendu du dropdown via **overlay fixed** (portal / `position: fixed` calculé depuis le trigger) pour échapper aux `overflow` des tableaux.
- Input `@Input() dropdownPlacement: 'auto' | 'top' | 'bottom'` (défaut `auto`).

### Option B — Contexte factures uniquement

- Sur `.lignes-table-wrapper` : `overflow: visible` lorsque un select est ouvert (classe `.lignes-table-wrapper--dropdown-open`).
- Augmenter `z-index` et retirer `overflow-x: auto` si non indispensable, ou le déplacer sur le modal entier.

### Critères UX cibles

- Liste TVA **entièrement visible** sans scroll interne du wrapper lignes.
- Pas de scrollbar horizontale/verticale parasite sur `.lignes-table-wrapper` à l'ouverture.
- Ouverture vers le **haut** si la ligne est en bas du modal (comportement `auto`).
- Fermeture au clic extérieur, scroll modal, ou Escape — comportement actuel conservé.
- Fonctionne avec **1 à N lignes** et sur écran réduit (modal responsive existant).

## Critères d'acceptation

- [ ] Ouvrir le sélecteur TVA sur la 1ʳᵉ ligne : liste visible, non clipée.
- [ ] Ouvrir le sélecteur TVA sur la **dernière** ligne (ou après ajout de plusieurs lignes) : liste visible (drop-up ou overlay), mise en page intacte.
- [ ] Aucune scrollbar n'apparaît sur `.lignes-table-wrapper` lors de l'ouverture du dropdown TVA.
- [ ] Le scroll principal du modal (`modal-body`) reste utilisable ; le dropdown reste ancré visuellement au champ.
- [ ] Sélection d'un taux met à jour `ligne.taux_tva_id` et recalcule HT/TVA/TTC (`calcLigne`).
- [ ] Pas de régression sur le sélecteur **Tiers** (même composant) dans le même modal.
- [ ] Test manuel documenté : scénario 3+ lignes, TVA ouverte ligne 1 et ligne 3.

## Hors périmètre

- Refonte complète du tableau lignes (grille → cards mobile) — ticket séparé si besoin.
- Changement des taux TVA API / modèle métier.

## Definition of Done

- Correctif dans `searchable-select.ts` (idéal) et/ou styles `factures.ts`.
- Validation visuelle desktop + largeur modal ~860px et ~96vw mobile.
- Ticket `terminé` → archivé `tickets/Epic 1/`.

## Fichiers impactés

- `frontend/src/app/components/ui/searchable-select.ts` (positionnement dropdown, option `auto` flip)
- `frontend/src/app/pages/factures/factures.ts` (styles `.lignes-table-wrapper`, éventuelle classe d'état)
- (Optionnel) tests e2e / story visuelle si existants
