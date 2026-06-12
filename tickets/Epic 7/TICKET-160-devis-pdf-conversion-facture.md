# TICKET-160 — Devis — PDF + conversion devis → facture

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Backend devis |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Facturation |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 159 |

## Contexte

Un devis doit pouvoir être transmis au client (PDF) puis transformé en facture en un clic une fois accepté — c'est toute la valeur du cycle de vente intégré. `pdf_service.py` expose déjà `generate_facture_pdf` et `generate_avoir_pdf` (ReportLab) : même pattern à suivre.

## Objectif

1. Générer le PDF d'un devis (`generate_devis_pdf`)
2. Convertir un devis ACCEPTE en facture BROUILLON

## API

| Route | Permission | Description |
|---|---|---|
| `GET /api/devis/{id}/pdf` | `DEVIS_READ` | PDF du devis (tous statuts sauf BROUILLON → 422 « Le devis doit être envoyé pour générer un PDF ») |
| `POST /api/devis/{id}/convertir` | `FACTURES_WRITE` | Crée la facture, lie le devis |

## Règles de conversion

- Seul un devis **ACCEPTE** est convertible — sinon HTTP 422 message français
- Un devis déjà **CONVERTI** ne peut pas l'être deux fois — HTTP 409
- La facture créée : `type=VENTE`, `statut=BROUILLON`, mêmes tiers/lignes/totaux, `reference_externe = numero du devis`, numéro facture généré par le mécanisme existant
- Transaction atomique : création facture + lignes + passage devis CONVERTI + `devis.facture_id` dans un seul commit (pattern TICKET-145), rollback complet en cas d'échec
- La facture reste un BROUILLON ordinaire : émission, écriture GL et PDF suivent le flux facture existant sans modification

## PDF devis

- En-tête société depuis `ParametresSociete` (logo, SIRET, TVA intracom) via `get_societe_config`
- Mention « Devis » + numéro + date de validité bien visibles
- Tableau lignes identique au PDF facture, totaux HT/TVA/TTC
- Pied de page : « Devis valable jusqu'au {date_validite} — bon pour accord, signature »

## Critères d'acceptation

- [ ] `generate_devis_pdf(devis, societe)` dans `pdf_service.py`, même style que les PDF existants
- [ ] Conversion atomique vérifiée : si la création de facture échoue, le devis reste ACCEPTE
- [ ] La réponse de conversion retourne la facture créée (`ApiResponse[FactureRead]`)
- [ ] Double conversion → 409, devis non accepté → 422, messages français
- [ ] Audit : action `CONVERSION_DEVIS` tracée via `audit_service`

## Definition of Done

- Flux complet vérifié : créer devis → envoyer → accepter → convertir → émettre la facture générée

## Fichiers impactés

- `backend/pdf_service.py`
- `backend/routers/facturation/devis.py`
- `backend/schemas.py`
- `backend/messages.py`
- `backend/audit_service.py` (nouvelle action si enum)
