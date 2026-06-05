# TICKET-090 — Frontend : intercepteur Angular X-Tenant-ID + tenant store

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 3 — Frontend multi-tenant |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / Intercepteurs |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-089 |

## Contexte

Le backend résout le tenant depuis le JWT. Par sécurité et pour la traçabilité, le frontend envoie aussi `X-Tenant-ID` en header sur chaque requête API. L'intercepteur existant gère l'auth ; il faut l'étendre ou créer un intercepteur dédié pour le tenant.

## Objectif

Créer `interceptors/tenant.interceptor.ts` : ajoute `X-Tenant-ID: {slug}` à chaque requête vers `/api/*`. Créer un `TenantStore` (signal) pour stocker le tenant courant côté frontend.

## Critères d'acceptation

- [ ] `TenantStore` service :
  - Signal `currentTenant: Signal<TenantInfo | null>`
  - `setTenant(tenant: TenantInfo)` appelé après login réussi
  - `clearTenant()` appelé au logout
  - Persistance en sessionStorage (pas localStorage — sécurité : non partagé entre onglets)
- [ ] `tenant.interceptor.ts` :
  - Récupère `slug` depuis `TenantStore`
  - Ajoute header `X-Tenant-ID: slug` sur toutes les requêtes `/api/*`
  - Bypass sur `/api/auth/login` (pas encore de tenant)
- [ ] Enregistrement dans `app.config.ts` (providers)
- [ ] `AuthService.logout()` appelle `TenantStore.clearTenant()`
- [ ] Tests Vitest : intercepteur ajoute bien le header ; bypass sur login

## Definition of Done

- Header `X-Tenant-ID` présent dans chaque requête API (vérifiable dans DevTools)
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `frontend/src/app/interceptors/tenant.interceptor.ts` (nouveau)
- `frontend/src/app/services/tenant-store.service.ts` (nouveau)
- `frontend/src/app/app.config.ts`
- `frontend/src/app/services/auth.service.ts`
- `frontend/src/app/models/index.ts`
