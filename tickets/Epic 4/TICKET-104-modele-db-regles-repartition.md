# TICKET-104 — Modèle DB règles de répartition automatique

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 2 — Backend modèle |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / BDD |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-102 |

## Contexte

L'architecture Epic 4 (TICKET-102) définit les entités. Aujourd'hui seules `RepartitionAnalytique` / `RepartitionLigne` existent (répartition manuelle post-écriture).

## Objectif

Ajouter le modèle SQLAlchemy et la migration Alembic `0011` :

```python
RegleRepartition       # libelle, type_cle, axe_cible_id, compte_source_prefix?, periode?, is_active
RegleRepartitionLigne  # regle_id, section_id?, axe_id, pourcentage ou poids
ExecutionRepartition   # regle_id, periode, mode SIMULATION|EXECUTION, statut, executed_by, executed_at
ExecutionRepartitionLigne  # execution_id, ecriture_source_id, repartition_id?, montant_total, detail JSON
```

## Critères d'acceptation

- [ ] Modèles dans `backend/models.py` + enums `TypeCleRepartition`, `StatutExecution`
- [ ] Migration Alembic `0011_regles_repartition_auto.py` idempotente (pattern migrations 0003–0010)
- [ ] Schémas Pydantic create/update/response dans `schemas.py`
- [ ] Relations cohérentes avec `AxeAnalytique`, `SectionAnalytique`, `EcritureAnalytique`
- [ ] `pytest` : création modèles en SQLite mémoire (test minimal)

## Definition of Done

- `alembic upgrade head` OK sur tenant vierge
- Pas de régression `pytest tests/` existants

## Fichiers impactés

- `backend/models.py`
- `backend/schemas.py`
- `backend/migrations/versions/0011_regles_repartition_auto.py`
- `backend/tests/test_regles_repartition_models.py` (nouveau)
