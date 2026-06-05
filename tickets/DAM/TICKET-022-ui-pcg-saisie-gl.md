# TICKET-022 — Plan comptable arborescence et saisie GL

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | PCG / Grand livre |
| **Effort estimé** | L (5–8 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013, TICKET-036 (recommandé — charts + hiérarchie) |
| **Référence** | [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md) |

## Objectif

- Arborescence classes → comptes généraux (navigation PCG)
- Saisie écriture GL multi-lignes avec équilibre débit/crédit en temps réel

## Critères d'acceptation

- [ ] Vue tree ou nested list **plan actif** (PCG ou SYSCOHADA) avec recherche
- [ ] Formulaire GL : ajout/suppression lignes, total débit = crédit avant submit
- [ ] Validation erreurs API 422 affichées
- [ ] Sélecteur compte avec SearchableSelect existant

## Fichiers impactés

- Nouvelle ou enrichie page PCG
- `frontend/src/app/pages/grand-livre/*`
