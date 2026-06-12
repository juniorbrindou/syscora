# TICKET-168 — UI factures récurrentes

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
| **Dépendances** | 165, 166 |

## Contexte

Le backend (161/162) gère les modèles récurrents et leur génération automatique. L'utilisateur doit pouvoir créer un abonnement, suivre la prochaine émission et retrouver les factures générées.

## Objectif

Page `/factures-recurrentes` : CRUD des modèles, pause/reprise, génération manuelle, historique des factures générées.

## Fonctionnalités

- **Liste** : libellé, tiers, périodicité, prochaine émission (mise en évidence si ≤ 7 jours), nb factures générées, badge actif/en pause
- **Formulaire** (modale ou composant dédié) : libellé, tiers, périodicité (select 4 valeurs), jour d'émission (1–28), date début, date fin optionnelle, échéance en jours, lignes avec picker articles (166), totaux prévisionnels
- **Actions** : Modifier, Pause/Reprendre (toggle avec confirmation), Supprimer (confirmation — précise que les factures générées restent), « Générer maintenant » (confirmation + message succès avec numéro de la facture créée)
- **Détail** : liste des factures générées avec liens vers `/factures`

## Critères d'acceptation

- [ ] Route `/factures-recurrentes` lazy-loadée + `authGuard`
- [ ] Validation formulaire : jour 1–28, date fin > date début, au moins une ligne
- [ ] « Générer maintenant » crée une facture BROUILLON et rafraîchit compteur + prochaine émission
- [ ] Toggle pause visible immédiatement (badge), erreurs via `getApiErrorMessage`
- [ ] `takeUntilDestroyed(destroyRef)`, forkJoin données initiales
- [ ] Specs : 4 cas min. (affichage liste, validation formulaire, toggle, génération)
- [ ] `npm run build` et `npm test` verts

## Definition of Done

- Démo : créer un modèle mensuel, générer manuellement, retrouver la facture dans `/factures`

## Fichiers impactés

- `frontend/src/app/pages/factures-recurrentes/**` (créer)
- `frontend/src/app/app.routes.ts`
