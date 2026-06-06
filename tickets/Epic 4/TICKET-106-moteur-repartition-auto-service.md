# TICKET-106 — Moteur de répartition automatique (service)

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 2 — Backend moteur |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Métier |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-104, TICKET-105 |

## Contexte

Cœur métier Epic 4 : appliquer une règle sur un ensemble d'écritures analytiques sources et produire des répartitions conformes au modèle existant.

## Objectif

Implémenter `backend/repartition_auto_service.py` :

1. **`select_ecritures_sources(regle, periode)`** — filtre écritures sans répartition existante, comptes charges (prefix configurable), période comptable
2. **`compute_lignes(regle, montant)`** — calcule lignes cibles selon `TypeCleRepartition`
3. **`apply_rounding(lignes, montant_total)`** — ajustement centime d'arrondi (dernière ligne)
4. **`simulate(regle, periode)`** → `ExecutionRepartition` en mémoire (non persisté ou statut SIMULATION)
5. **`execute(regle, periode, user_id)`** → crée `RepartitionAnalytique` + `RepartitionLigne` par écriture source

## Critères d'acceptation

- [ ] Type `FIXE` : pourcentages de la règle appliqués tel quel
- [ ] Type `PROPORTIONNEL_SECTION` : répartition selon poids sections actives de l'axe cible
- [ ] Refus si écriture source a déjà une répartition (HTTP 409 ou skip documenté)
- [ ] Refus si période comptable clôturée (réutiliser `periode_service`)
- [ ] Tests unitaires : 1000 € / 60-40, arrondi 33.33×3, période vide
- [ ] Service sans dépendance HTTP (testable isolément)

## Definition of Done

- Couverture cas limites documentée dans docstrings
- `pytest backend/tests/test_repartition_auto_service.py` vert

## Fichiers impactés

- `backend/repartition_auto_service.py` (nouveau)
- `backend/tests/test_repartition_auto_service.py` (nouveau)
