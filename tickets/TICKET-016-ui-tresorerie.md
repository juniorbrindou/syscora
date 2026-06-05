# TICKET-016 — Module trésorerie (frontend)

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P1 — Critique |
| **Statut** | ouvert |
| **Module** | Trésorerie |
| **Effort estimé** | L (5–8 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013 ; backend [DAM/005](./DAM/TICKET-005-import-ofx-mt940.md) |

## Objectif

Pages trésorerie absentes aujourd’hui : comptes bancaires, liste transactions, import fichiers.

## Périmètre

- CRUD comptes bancaires (liste + création)
- Liste transactions par compte (filtre rapproché / non)
- Upload CSV, OFX, MT940 avec retour `{ imported, skipped, errors }`
- Entrée menu « Trésorerie »

## Critères d'acceptation

- [ ] Routes Angular + lazy load
- [ ] Méthodes API dans `api.service.ts` pour tous endpoints trésorerie
- [ ] Import affiche résumé post-upload
- [ ] Permission `tresorerie.read` / `tresorerie.write` respectées

## Fichiers impactés

- `frontend/src/app/pages/tresorerie/` (nouveau)
- `api.service.ts`, `app.routes.ts`, menu shell
