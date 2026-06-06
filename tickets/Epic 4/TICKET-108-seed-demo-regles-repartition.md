# TICKET-108 — Seed démo & données de test répartition auto

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 2 — Backend données |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Seeders |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-105 |

## Contexte

Démos et tests E2E ont besoin de règles pré-configurées et d'écritures charges non réparties.

## Objectif

Étendre le seeder tenant (`backend/seeders/orchestrator.py` ou seeder dédié) :

- 2 règles demo : « Frais généraux IT/MKT 70-30 » (FIXE) et « Clé sections CC » (PROPORTIONNEL)
- 5 écritures charges compte 606xxx sans répartition existante
- Option CLI `--demo-repartition-rules` ou inclus dans `--demo-data` existant

## Critères d'acceptation

- [ ] Seed idempotent (pas de doublons libellé règle)
- [ ] Visible après `tenant-create --demo-data`
- [ ] Documenté dans `backend/seeders/README.md`
- [ ] Test pytest vérifie présence règles après seed

## Definition of Done

- `python cli_admin.py tenant-create ... --demo-data` inclut les règles

## Fichiers impactés

- `backend/seeders/orchestrator.py`
- `backend/seeders/README.md`
- `backend/tests/test_seeders.py`
