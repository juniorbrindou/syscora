# TICKET-037 — Sidebar rétractable : impossibilité de la rouvrir

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Layout / Shell |
| **Effort estimé** | S (0,5–1 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-024 (UX transversal shell) — chevauchement partiel |

## Contexte

La sidebar principale (`app-shell`) est **rétractable** via le bouton `.collapse-btn` dans l'en-tête de marque. Un clic applique la classe `collapsed` sur `.shell`, ce qui réduit la largeur de la sidebar (232 px → 56 px) et masque les libellés de navigation.

**Problème signalé :** une fois la sidebar rétractée, l'utilisateur ne parvient pas à la ramener à son état initial (déployée). La navigation reste bloquée en mode icônes seules, sans moyen évident de restaurer les libellés et la largeur normale.

## Analyse technique (état actuel)

Fichiers concernés :

- `frontend/src/app/layout/shell.html` — bouton `(click)="toggleSidebar()"` sur `.collapse-btn`
- `frontend/src/app/layout/shell.ts` — signal `collapsed`, méthode `toggleSidebar()`
- `frontend/src/app/layout/shell.css` — styles `.shell.collapsed` et visibilité du bouton

Points suspects identifiés dans le CSS :

1. **Visibilité du bouton en mode déployé** : `.collapse-btn { opacity: 0 }` — visible uniquement au `:hover` de `.sidebar`. Comportement voulu mais peu discoverable.
2. **Mode rétracté** : `.shell.collapsed .collapse-btn { opacity: 1 }` — le bouton devrait rester visible, mais la sidebar a `overflow: hidden` et une largeur de 56 px ; le bouton (22 px) + la marque (28 px) + paddings peuvent le **clipper** ou le rendre difficile à cliquer.
3. **Mobile (`max-width: 900px`)** : `.collapse-btn { display: none }` — aucun contrôle de rétraction/réouverture sur petit écran ; si l'état `collapsed` est conservé (session, resize), l'utilisateur ne peut plus agir sur la sidebar.
4. **Persistance absente** : l'état `collapsed` n'est pas sauvegardé volontairement, mais un resize fenêtre ou un rendu CSS peut laisser l'UI dans un état incohérent.

## Objectif

Garantir qu'après rétraction de la sidebar, l'utilisateur dispose **toujours** d'un contrôle clair, accessible et cliquable pour la **redéployer**, sur desktop et mobile.

## Piste de correction recommandée

- Rendre le bouton expand/collapse **toujours visible** (ou visible en mode rétracté sans dépendre du hover).
- Repositionner le bouton en mode rétracté (centré sous la marque, ou flottant en bord de sidebar) pour éviter le clipping `overflow: hidden`.
- Ajouter un **aria-label** dynamique cohérent (`Réduire` / `Développer`) — déjà partiellement en place, à vérifier après fix.
- Sur mobile : soit désactiver la rétraction, soit fournir un bouton hamburger / chevron équivalent dans la barre principale.
- (Optionnel) Persister la préférence utilisateur dans `localStorage` avec restauration fiable au chargement.

## Critères d'acceptation

- [ ] Clic sur le bouton de rétraction → sidebar passe en mode icônes (56 px).
- [ ] Clic sur le **même** bouton (ou contrôle équivalent visible) → sidebar revient en mode déployé (232 px) avec libellés visibles.
- [ ] Le bouton de réouverture reste visible et cliquable **sans** hover préalable en mode rétracté.
- [ ] Aucun élément du bouton n'est masqué par `overflow: hidden` (zone cliquable ≥ 44×44 px recommandé).
- [ ] Comportement correct après redimensionnement fenêtre (desktop ↔ mobile).
- [ ] Accessibilité : `aria-expanded` sur le déclencheur + label « Développer la navigation » / « Réduire la navigation ».
- [ ] Test manuel documenté dans la PR (scénario : réduire → naviguer → rouvrir).

## Definition of Done

- Correctif dans `shell.html` / `shell.css` (et `shell.ts` si persistance).
- Pas de régression sur le menu horizontal mobile (< 900 px).
- Ticket marqué `terminé` et déplacé vers `tickets/Epic 1/` après validation.

## Fichiers impactés

- `frontend/src/app/layout/shell.html`
- `frontend/src/app/layout/shell.ts`
- `frontend/src/app/layout/shell.css`
