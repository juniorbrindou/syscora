# TICKET-084 — Refactor services métier : chemins fichiers et emails par tenant

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Services |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-079, TICKET-083 |

## Contexte

Plusieurs services métier génèrent ou référencent des fichiers (pdf_service, email_service) ou ont un comportement qui doit être scopé par tenant (matching_service pour le rapprochement bancaire, facturation_comptable, budget_service). Ces services doivent recevoir le `tenant_slug` pour résoudre les bons chemins et contextes.

## Objectif

Refactoriser les services métier pour qu'ils soient tenant-aware là où nécessaire. Principalement : chemins de fichiers, FROM des emails, et contexte de rapports.

## Critères d'acceptation

- [ ] `pdf_service.py` : tous les `open()` / `save()` utilisent `TenantFileService.get_pdfs_dir(tenant_slug)`
- [ ] `email_service.py` : le FROM et les URLs de lien (reset password, verify email) utilisent `FRONTEND_URL` du tenant (configurable via `TenantConfig` ou env global)
- [ ] `matching_service.py` : aucun changement nécessaire (opère sur la session DB déjà tenant-aware)
- [ ] `facturation_comptable.py` : aucun changement nécessaire
- [ ] `budget_service.py` : aucun changement nécessaire
- [ ] `audit_service.py` : log ajouté avec `tenant_slug` dans les détails (pour corrélation log)
- [ ] `rapport_service.py` (si existant) : exports CSV/Excel écrits dans `TenantFileService.get_exports_dir(tenant_slug)`
- [ ] Routes d'export (`/api/rapports/export`, `/api/grand-livre/export`, `/api/ecritures/export`) : chemin résolu via tenant courant
- [ ] Tests : PDF généré dans le bon répertoire tenant

## Definition of Done

- Aucun fichier généré dans un chemin global non-tenant
- Emails envoyés avec les URLs correctes par tenant
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/pdf_service.py`
- `backend/email_service.py`
- `backend/audit_service.py`
- `backend/router_rapports.py` (export)
