# Seeders plans comptables

## Usage

- Tous les seeders: `python -m seeders`
- Un seul plan: `python -m seeders --plan PCG`
- Simulation: `python -m seeders --dry-run`
- Forcer réimport: `python -m seeders --force`

## Principes

- Orchestrateur idempotent via `seed_version` dans `chart_registry`
- Données externalisées en YAML (`seeders/plans/**`)
- Rollback automatique en cas d'erreur

