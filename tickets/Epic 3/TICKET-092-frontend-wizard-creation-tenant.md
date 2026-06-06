# TICKET-092 — Frontend : wizard de création d'un nouveau tenant (onboarding)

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
| **Dépendances** | TICKET-091 |

## Contexte

Créer un tenant implique : choisir un nom, un plan comptable (PCG ou SYSCOHADA), créer l'admin du tenant, initialiser la DB et les répertoires. Ce processus est multi-étapes et peut prendre quelques secondes (init DB). Le wizard guide l'opérateur pas à pas avec feedback en temps réel.

## Objectif

Créer un wizard multi-étapes (`pages/superadmin/create-tenant/`) pour l'onboarding d'un nouveau client. Le wizard communique avec `POST /api/superadmin/tenants` qui déclenche la création complète côté backend.

## Critères d'acceptation

- [ ] Étape 1 — Informations société :
  - Nom de la société (obligatoire)
  - Slug auto-généré (éditable, validation : alphanumérique + tirets, unique)
  - Statut initial (active / trial)
  - Date d'expiration si trial (optionnel)
- [ ] Étape 2 — Plan comptable :
  - Choix PCG (France) ou SYSCOHADA (OHADA)
  - Description courte du plan choisi
- [ ] Étape 3 — Administrateur tenant :
  - Email admin du tenant
  - Mot de passe (ou généré automatiquement)
  - Confirmation : affichage des credentials générés (à copier avant de continuer)
- [ ] Étape 4 — Confirmation & création :
  - Récapitulatif des choix
  - Bouton "Créer le tenant"
  - Loader pendant la création (init DB ~3-10s)
  - Succès : affiche les infos de connexion (URL, login/password)
  - Erreur : message explicite (slug déjà pris, erreur DB)
- [ ] Backend `POST /api/superadmin/tenants` : déclenche `TenantRegistry.create_tenant()`
- [ ] Validation slug en temps réel (debounce 500ms → `GET /api/superadmin/tenants/{slug}/check`)

## Definition of Done

- Wizard complet fonctionnel de bout en bout
- Nouveau tenant accessible immédiatement après création
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `frontend/src/app/pages/superadmin/create-tenant/` (nouveau)
- `backend/router_superadmin.py` (endpoints création + check slug)
- `backend/schemas.py` (TenantCreate, TenantCreateResponse)
