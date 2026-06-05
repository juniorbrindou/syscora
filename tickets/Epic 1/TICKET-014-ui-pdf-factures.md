# TICKET-014 — UI téléchargement PDF factures

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Module** | Facturation |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-013 ; backend TICKET-001 |

## Critères d'acceptation

- [x] `api.service.downloadFacturePdf(id)` → blob + téléchargement navigateur
- [x] Bouton visible uniquement si statut éligible (EMISE / PAYEE)
- [x] Gestion 403 / 400 avec message page
- [x] Nom fichier = numéro facture
