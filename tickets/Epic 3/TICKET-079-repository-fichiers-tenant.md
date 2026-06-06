# TICKET-079 — Repository fichiers : structure par tenant, TenantFileService

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 1 — Fondation tenant |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Stockage fichiers |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-075 |

## Contexte

Chaque tenant génère des fichiers : PDFs de factures, exports FEC/CSV, logos société, pièces jointes. Ces fichiers doivent être isolés dans un répertoire propre au tenant, référencé dans `Tenant.files_path`. Le `pdf_service.py` actuel écrit dans un chemin global — il doit lire le chemin depuis le tenant courant.

## Objectif

Créer `backend/tenant_file_service.py` : service de gestion des fichiers par tenant. Refactoriser `pdf_service.py` pour utiliser ce service.

## Critères d'acceptation

- [ ] Structure de répertoires créée à l'initialisation de chaque tenant :
  ```
  {TENANTS_ROOT}/{slug}/
    pdfs/        — factures PDF générées
    exports/     — exports FEC, CSV, Excel
    uploads/     — logos, pièces jointes
    backups/     — sauvegardes DB (voir TICKET-097)
  ```
- [ ] `TENANTS_ROOT` depuis variable env `TENANTS_FILES_ROOT` (ex: `/var/syscora/tenants` ou `data/tenants` en dev)
- [ ] `TenantFileService` avec méthodes :
  - `get_tenant_root(slug) → Path`
  - `get_pdfs_dir(slug) → Path`
  - `get_exports_dir(slug) → Path`
  - `get_uploads_dir(slug) → Path`
  - `init_tenant_dirs(slug)` — crée les sous-répertoires
  - `cleanup_tenant_dirs(slug)` — supprime tout (archivage tenant)
- [ ] `pdf_service.py` refactorisé : chemin PDF résolu via `TenantFileService.get_pdfs_dir(tenant_slug)`
- [ ] Permissions filesystem correctes (pas de traversal cross-tenant)
- [ ] `.env.example` mis à jour avec `TENANTS_FILES_ROOT`
- [ ] Dev : `TENANTS_FILES_ROOT=./data/tenants` (chemin relatif acceptable en dev)

## Definition of Done

- Répertoires créés automatiquement à la création d'un tenant
- pdf_service génère les PDFs dans le bon répertoire tenant
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/tenant_file_service.py` (nouveau)
- `backend/pdf_service.py` (refactorisé)
- `backend/.env.example` (ajout `TENANTS_FILES_ROOT`)
- `docker-compose.yml` (volume `tenants_files_data`)
