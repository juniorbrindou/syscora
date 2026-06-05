# TICKET-035 — PlanCompteConfig (comptes système par plan)

| Champ | Valeur |
|---|---|
| **Phase** | 5 — Plans comptables |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | PCG / SYSCOHADA / Config |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-033, TICKET-034 |
| **Référence** | [ARCHITECTURE-PLANS-COMPTABLES.md](./ARCHITECTURE-PLANS-COMPTABLES.md) |

## Contexte

`facturation_comptable.py`, `router_paiements.py` et d’autres modules référencent `411000`, `401000`, `445700` en dur. Inutilisable quand le plan actif est SYSCOHADA.

## Objectif

Table + service de résolution des comptes système par plan, seedée avec les charts V1.

## Périmètre

### In scope

- Table `plan_compte_config` : FK registre plan, clé role (`CLIENT_COLLECTIF`, `FOURNISSEUR_COLLECTIF`, `BANQUE`, `CAISSE`, `TVA_COLLECTEE`, `TVA_DEDUCTIBLE`, `CAPITAL`, `RESULTAT`, …), FK `compte_general_id`
- Service `plan_compte_service.get_compte(plan, role)` avec cache request-scoped
- Seed config depuis `system_role` des comptes (033–034) ou YAML dédié
- API admin : `GET /pcg/config` (lecture seule V1)

### Out of scope

- Édition UI des mappings (admin avancé V2)
- Multi-société

## Critères d'acceptation

- [ ] Zéro constante `411000`/`401000` dans `facturation_comptable.py`
- [ ] Tests paramétrés PCG + SYSCOHADA
- [ ] Erreur 422 explicite si rôle système manquant pour le plan actif
- [ ] Migration Alembic + downgrade documenté

## Fichiers impactés

- `backend/models.py`, `backend/plan_compte_service.py`
- `backend/facturation_comptable.py`, `backend/router_paiements.py`
- `backend/migrations/versions/0008_*.py`
