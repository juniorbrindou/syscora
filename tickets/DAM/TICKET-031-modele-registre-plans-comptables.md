# TICKET-031 — Modèle de données & registre des plans comptables

| Champ | Valeur |
|---|---|
| **Phase** | 5 — Plans comptables |
| **Priorité** | P1 — Critique |
| **Statut** | ouvert |
| **Module** | PCG / SYSCOHADA / Infrastructure |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |
| **Référence** | [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md) |

## Contexte

PCG et SYSCOHADA coexistent via `chart_of_accounts`, mais sans registre versionné, sans hiérarchie compte parent/enfant, et sans rôles système (client, TVA, banque). Les seeders sont embarqués dans `main.py`.

## Objectif

Poser le socle de données extensible pour deux plans (puis N plans), documenté et migré.

## Périmètre

### In scope

- Table `chart_registry` : code, libelle, version, locale, `numero_pattern`, `seed_version`, `is_builtin`
- Colonnes optionnelles sur `CompteGeneral` : `parent_id`, `niveau`, `is_collectif`, `allow_manual_entry`, `system_role` (nullable enum)
- Migration Alembic + schémas Pydantic
- Seed registre PCG + SYSCOHADA (2 lignes)

### Out of scope

- Fichiers YAML de comptes (→ 033–034)
- Refactor seeders (→ 032)
- UI

## Critères d'acceptation

- [ ] Migration `upgrade head` crée registre + colonnes sans casser données existantes
- [ ] API `/pcg/plan` expose version et libellé depuis registre
- [ ] Comptes seed existants restent valides (`parent_id` null, `niveau=3` par défaut)
- [ ] Tests modèle : unicité numero/plan inchangée

## Fichiers impactés

- `backend/models.py`, `backend/schemas.py`
- `backend/migrations/versions/0007_*.py`
- `backend/router_pcg.py` (enrichissement réponse plan)
