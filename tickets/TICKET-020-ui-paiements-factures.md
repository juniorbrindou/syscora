# TICKET-020 — UI paiements factures

| Champ | Valeur |
|---|---|
| **Phase** | 3 — Frontend |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Facturation / Trésorerie |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-016, TICKET-014 ; backend `router_paiements.py` |

## Objectif

Enregistrer un paiement sur facture émise : montant, date, mode, compte bancaire → statut PAYEE + écriture GL.

## Critères d'acceptation

- [ ] Modal ou page « Enregistrer paiement » depuis facture EMISE
- [ ] Liste paiements sur détail facture
- [ ] Annulation paiement avec confirmation
- [ ] `api.service` : create/list/delete paiements

## Fichiers impactés

- `frontend/src/app/pages/factures/*`
- `api.service.ts`, modèles
