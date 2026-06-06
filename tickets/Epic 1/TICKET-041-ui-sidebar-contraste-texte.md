# TICKET-041 — Sidebar menu : contraste insuffisant du texte (foreground)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend / polish UX |
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Layout / Shell |
| **Effort estimé** | S (0,5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-024 (UX transversal) — chevauchement thème |

## Contexte

La sidebar de navigation (`app-shell`) utilise un **fond sombre** (`--sidebar-bg: #0E0E12`). Ce choix est volontaire et ne pose pas de problème.

**Problème signalé :** la **couleur de premier plan** (texte, libellés, icônes) n'est pas assez claire. Les entrées de menu sont difficiles à lire ; le texte paraît grisâtre plutôt que blanc/lumineux, ce qui nuit à la lisibilité au quotidien.

## Analyse technique (état actuel)

### Variables design system — `frontend/src/styles.css`

```css
--sidebar-bg:           #0E0E12;
--sidebar-text:         #9898B2;   /* gris violacé — contraste faible */
--sidebar-active-text:  #D4AA6A;   /* or — OK pour item actif */
```

### Couleurs en dur — `frontend/src/app/layout/shell.css`

| Élément | Couleur actuelle | Problème |
|---|---|---|
| `.nav-item` | `var(--sidebar-text)` | Lisibilité insuffisante |
| `.nav-icon` | hérite + `opacity: 0.55` | Double atténuation |
| `.section-text` (titres de section) | `#52526E` | Très faible contraste |
| `.brand-text` | `#D8CFBF` | Acceptable mais encore terne |
| `.user-name` | `#C4B8A8` | Moyen |
| `.user-role` | `#606080` | Très faible |
| `.theme-btn`, `.logout-btn` | `var(--sidebar-text)` | Idem nav |
| `.nav-settings-item` | `opacity: 0.75` | Encore plus atténué |
| `.collapse-btn` | `#585878` | Peu visible |

Le thème sombre global (`[data-theme="dark"]`) ne redéfinit **pas** les variables `--sidebar-*` : la sidebar reste identique quel que soit le toggle thème clair/sombre de la zone principale.

## Objectif

Améliorer la **lisibilité du menu** en augmentant le contraste du texte et des icônes sur fond sombre, sans changer l'identité visuelle « registre doré » (item actif en or conservé).

## Piste de correction recommandée

### 1. Tokens sidebar (prioritaire)

Ajuster dans `styles.css` :

| Token | Valeur actuelle | Cible indicative |
|---|---|---|
| `--sidebar-text` | `#9898B2` | `#D8D8E8` ou `#E4E4EC` |
| `--sidebar-text-muted` *(nouveau)* | — | `#A8A8BC` (sections, rôle utilisateur) |
| `--sidebar-icon-opacity` *(nouveau)* | 0.55 en dur | `0.85` par défaut, `1` au hover/actif |

Conserver `--sidebar-active-text: #D4AA6A` pour l'état actif.

### 2. Nettoyage `shell.css`

- Remplacer les hex en dur (`#52526E`, `#606080`, `#585878`, `#C4B8A8`) par les tokens sidebar.
- Supprimer ou réduire `opacity: 0.75` sur `.nav-settings-item` si le contraste global est corrigé.
- Vérifier tooltips mode collapsed (`.nav-item::after`) : texte déjà `#C4B8A8` → aligner sur le nouveau token.

### 3. Accessibilité

- Viser **WCAG 2.1 AA** : ratio de contraste ≥ **4,5:1** pour le texte normal (13 px) sur `#0E0E12`.
- Vérifier avec un outil (Lighthouse, Contrast Checker) sur : item inactif, hover, actif, section label, footer utilisateur.
- Ne pas confondre « blanc pur » (#FFF) et « clairement visible » : un blanc cassé `#E8E6E3` ou gris clair `#D8D8E8` suffit et reste cohérent avec la charte.

### 4. Non-régression

- Item **actif** : toujours distinguable (or + bordure gauche).
- Mode **rétracté** (TICKET-037) : icônes lisibles.
- Barre **mobile** horizontale (< 900 px) : libellés nav restent lisibles.

## Critères d'acceptation

- [ ] Libellés de menu (`.nav-label`) clairement lisibles sans effort sur fond `#0E0E12`.
- [ ] Icônes de navigation perceptibles sans hover (opacité ≥ 0,8 ou couleur explicite).
- [ ] Titres de section (« Comptabilité », « Facturation », …) lisibles (contraste AA).
- [ ] Footer utilisateur (nom, rôle) et boutons thème / déconnexion lisibles.
- [ ] État actif (or) et hover restent distincts de l'état par défaut.
- [ ] Contraste validé (outil ou capture Lighthouse ≥ AA sur texte menu).
- [ ] Pas de régression visuelle sur thème clair et thème sombre de l'application.

## Hors périmètre

- Changement de couleur de fond sidebar.
- Refonte complète du design system « Registre Doré ».

## Definition of Done

- Variables CSS mises à jour + styles `shell.css` harmonisés.
- Capture avant/après ou note de validation contraste dans la PR.
- Ticket `terminé` → archivé `tickets/Epic 1/`.

## Fichiers impactés

- `frontend/src/styles.css` (tokens `--sidebar-*`)
- `frontend/src/app/layout/shell.css` (couleurs en dur, opacités icônes)
