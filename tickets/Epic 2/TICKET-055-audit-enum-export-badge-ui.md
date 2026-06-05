# TICKET-055 — Enum ActionAudit.EXPORT + badge UI

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Audit |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-051](./TICKET-051-audit-verif-export-pdf.md) · [TICKET-052](./TICKET-052-audit-export-fec.md) |

## Contexte

Les exports (PDF, FEC, rapports) utilisent aujourd'hui `ActionAudit.UPDATE` avec libellé dans `details`. Le ticket 040 recommandait l'option B : enum `EXPORT` dédié pour filtrage et badge UI distinct.

## Objectif

Ajouter `EXPORT = "EXPORT"` à `ActionAudit`, migration Alembic si nécessaire, migrer les appels export existants, badge dédié dans la page audit frontend.

## Critères d'acceptation

- [ ] Enum `ActionAudit.EXPORT` dans `models.py`
- [ ] Migration Alembic si contrainte enum PostgreSQL
- [ ] Routes export (PDF, FEC, rapports audités) utilisent `EXPORT`
- [ ] `frontend/.../audit.ts` : badge couleur/libellé « Export »
- [ ] Filtre action audit inclut EXPORT
- [ ] Tests pytest mis à jour

## Definition of Done

- Rétrocompatibilité : entrées historiques UPDATE restent affichables

## Fichiers impactés

- `backend/models.py`
- `backend/migrations/versions/` (nouveau)
- `backend/router_facturation.py`
- `backend/router_rapports.py`
- `frontend/src/app/pages/audit/audit.ts`
- `frontend/src/app/models/index.ts`
