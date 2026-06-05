# TICKET-028 — Paramètres société (backend + UI)

| Champ | Valeur |
|---|---|
| **Phase** | Backend polish |
| **Priorité** | P3 — Amélioration |
| **Statut** | ouvert |
| **Module** | Paramétrage |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-014 |

## Contexte

PDF factures et documents utilisent variables env (`SOCIETE_*`). Pas de gestion admin.

## Objectif

Modèle `ParametresSociete` (singleton) + API CRUD admin + écran paramètres.

## Critères d'acceptation

- [ ] Champs : nom, adresse, SIRET, TVA intracom, logo URL optionnel
- [ ] PDF service lit BDD en priorité, fallback env
- [ ] Permission admin pour modification
- [ ] Migration Alembic

## Fichiers impactés

- `backend/models.py`, migration, router
- `frontend` page admin paramètres (peut être sous-ticket UI)
