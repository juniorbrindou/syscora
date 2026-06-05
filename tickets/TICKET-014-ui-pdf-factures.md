# TICKET-014 — UI téléchargement PDF factures

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P1 — Critique |
| **Statut** | ouvert |
| **Module** | Facturation |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-013 ; backend [DAM/001](./DAM/TICKET-001-export-pdf-factures.md) |

## Objectif

Bouton « Télécharger PDF » sur factures `EMISE` / `PAYEE`, consommant `GET /api/factures/{id}/pdf`.

## Critères d'acceptation

- [ ] `api.service.downloadFacturePdf(id)` → blob + téléchargement navigateur
- [ ] Bouton visible uniquement si statut éligible
- [ ] Gestion 403 / 400 avec toast ou message
- [ ] Nom fichier = numéro facture

## Fichiers impactés

- `frontend/src/app/pages/factures/*`
- `frontend/src/app/services/api.service.ts`
