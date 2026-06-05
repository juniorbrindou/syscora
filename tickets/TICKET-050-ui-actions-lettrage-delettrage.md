# TICKET-050 — Actions lettrage et délettrage UI

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Grand livre / Lettrage |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-048](./TICKET-048-ui-page-lettrage-gl.md) · [TICKET-049](./TICKET-049-api-service-lettrage.md) |

## Contexte

La création de lettrage exige un équilibre débit = crédit sur les lignes sélectionnées. Le délettrage supprime la lettre d'un groupe. L'UI doit guider l'utilisateur et afficher les erreurs métier (déséquilibre, ligne déjà lettrée).

## Objectif

Implémenter la sélection multi-lignes, la création de lettrage et le délettrage depuis la page lettrage.

## Critères d'acceptation

- [ ] Cases à cocher sur lignes non lettrées uniquement
- [ ] Indicateur temps réel : total débit, total crédit, écart
- [ ] Bouton « Lettrer » actif si ≥ 2 lignes et équilibre OK
- [ ] Confirmation succès avec lettre assignée (A, B, …)
- [ ] Sur lignes lettrées : bouton « Délettrer » par groupe (lettre)
- [ ] Messages d'erreur API affichés (400 déséquilibre, double lettrage)
- [ ] Rafraîchissement liste après action

## Definition of Done

- Scénario manuel : 2 lignes opposées 411 → lettrage A → délettrage → OK
- Parité comportement avec tests backend existants

## Fichiers impactés

- `frontend/src/app/pages/lettrage/`
- `frontend/src/app/services/api.service.ts`
