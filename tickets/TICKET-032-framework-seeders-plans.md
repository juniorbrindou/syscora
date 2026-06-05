# TICKET-032 — Framework seeders modulaire

| Champ | Valeur |
|---|---|
| **Phase** | 5 — Plans comptables |
| **Priorité** | P1 — Critique |
| **Statut** | ouvert |
| **Module** | Seed / Infrastructure |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-031 |
| **Référence** | [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md) |

## Contexte

`_seed_pcg` et `_seed_syscohada` dans `main.py` (~200 lignes) mélangent données et bootstrap. Difficile à étendre, tester et versionner.

## Objectif

Module `backend/seeders/` avec orchestrateur idempotent, appelé au démarrage et en CLI.

## Périmètre

### In scope

- `seeders/orchestrator.py` : `seed_all(db)`, ordre déterministe, rollback on error
- `seeders/base.py` : classe abstraite `ChartSeeder` (should_run, run, seed_version)
- Extraction MVP des listes actuelles depuis `main.py` (Python ou YAML minimal)
- CLI : `python -m seeders [--plan PCG|SYSCOHADA] [--dry-run]`
- `main.py` appelle `seed_all` au lieu des fonctions inline
- Tests : double exécution → pas de doublons

### Out of scope

- Charts complets (→ 033–034)
- Import CSV/FEC externe

## Critères d'acceptation

- [ ] Démarrage app = même contenu qu’avant refactor (régression 0)
- [ ] `seed_version` incrémenté dans registre après seed
- [ ] `--dry-run` logue actions sans commit
- [ ] Documentation courte dans `backend/seeders/README.md`

## Fichiers impactés

- `backend/seeders/**` (nouveau)
- `backend/main.py` (allègement)
- `backend/tests/test_seeders.py`
