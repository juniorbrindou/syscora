# TICKET-091 — Frontend SuperAdmin : dashboard de gestion des tenants

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 3 — Frontend multi-tenant |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / SuperAdmin |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-090, TICKET-080 |

## Contexte

L'opérateur de la plateforme (super-admin) doit pouvoir gérer les tenants depuis une interface web dédiée. Ce dashboard est accessible uniquement aux super-admins (rôle distinct des admins tenant). Il vit sur une route séparée, potentiellement sous un sous-domaine (`admin.syscora.com`).

## Objectif

Créer les pages SuperAdmin dans Angular : liste tenants, détail tenant, actions (suspendre, activer, créer). Ces pages utilisent un backend dédié (`/api/superadmin/*`) séparé des routes métier.

## Critères d'acceptation

- [ ] Route `/superadmin` protégée par `superAdminGuard` (vérifie rôle SuperAdmin dans JWT)
- [ ] Page `SuperAdminDashboard` :
  - Tableau des tenants : slug, name, plan, status, created_at, nb users (si disponible)
  - Filtres : status (active/suspended/trial/archived), plan (PCG/SYSCOHADA)
  - Actions par ligne : Détail, Suspendre/Activer, Supprimer (confirmation)
- [ ] Page `TenantDetail` :
  - Informations tenant (name, slug, plan, status, db_url masquée, files_path)
  - Liste des TenantConfig (clé/valeur)
  - Bouton "Créer tenant" → redirige vers wizard (TICKET-092)
- [ ] Backend `router_superadmin.py` :
  - `GET /api/superadmin/tenants` → liste tous les tenants (depuis master DB)
  - `GET /api/superadmin/tenants/{slug}` → détail
  - `PUT /api/superadmin/tenants/{slug}/suspend` → suspension
  - `PUT /api/superadmin/tenants/{slug}/activate` → activation
- [ ] Authentification super-admin : login séparé sur `/superadmin/login` (credentials SuperAdmin master DB)
- [ ] Pas de mélange avec les sessions tenant : JWT super-admin différent (claim `"role": "superadmin"`)

## Definition of Done

- Dashboard fonctionnel avec 2 tenants de test
- Actions suspend/activate reflétées immédiatement dans l'UI
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `frontend/src/app/pages/superadmin/` (nouveau dossier)
- `frontend/src/app/guards/super-admin.guard.ts` (nouveau)
- `frontend/src/app/app.routes.ts` (route /superadmin)
- `backend/router_superadmin.py` (nouveau)
- `backend/main.py` (enregistrement router)
