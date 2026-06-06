# TICKET-016 — Module trésorerie (frontend)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Module** | Trésorerie |
| **Effort estimé** | L (5–8 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-013 ; backend [TICKET-005](./TICKET-005-import-ofx-mt940.md) |

## Objectif

Pages trésorerie absentes aujourd’hui : comptes bancaires, liste transactions, import fichiers.

## Périmètre

- CRUD comptes bancaires (liste + création)
- Liste transactions par compte (filtre rapproché / non)
- Upload CSV, OFX, MT940 avec retour `{ imported, skipped, errors }`
- Entrée menu « Trésorerie »

## Critères d'acceptation

- [x] Routes Angular + lazy load
- [x] Méthodes API dans `api.service.ts` pour tous endpoints trésorerie
- [x] Import affiche résumé post-upload
- [x] Permission `tresorerie.read` / `tresorerie.write` respectées

## Fichiers impactés

- `frontend/src/app/pages/tresorerie/` (nouveau)
- `api.service.ts`, `app.routes.ts`, menu shell
