# TICKET-142 — Suppression sessionStorage tenant — migration vers signals mémoire

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Sécurité critique |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / Auth |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

`frontend/src/app/services/tenant-store.service.ts` persiste les informations du tenant courant (slug, nom, plan, statut) en `sessionStorage`. Pour un SaaS multi-tenant, ce stockage est problématique :
- Accessible par tout JavaScript de la page → vecteur XSS
- Un script malveillant peut lire `tenant_slug` + données sensibles
- Le JWT (stocké en cookie HTTP-only) est l'unique source de vérité pour le tenant — le sessionStorage est redondant

## Objectif

Supprimer toute persistance `sessionStorage` pour les données tenant. Utiliser uniquement des `signal()` Angular en mémoire (perdus au rechargement, reconstruits depuis `/api/auth/me` au démarrage).

## Critères d'acceptation

- [ ] `tenant-store.service.ts` : suppression de tout appel `sessionStorage.setItem` / `sessionStorage.getItem`
- [ ] Les données tenant sont stockées dans des `signal<TenantInfo | null>` privés du service
- [ ] Au rechargement de page, l'app appelle `/api/auth/me` pour reconstruire l'état (comportement déjà existant dans `auth.service.ts`)
- [ ] Aucune donnée sensible (tenant_slug, permissions, plan) ne persiste côté navigateur hors cookies HTTP-only
- [ ] Tests Vitest mis à jour si le service est testé
- [ ] Comportement UX inchangé : le tenant sélectionné reste actif pendant la session browser sans rechargement

## Definition of Done

- `sessionStorage` n'est plus utilisé pour les données tenant
- L'app se réhydrate correctement depuis `/api/auth/me` au rechargement
- Aucune régression sur la sélection de tenant / switch-tenant

## Fichiers impactés

- `frontend/src/app/services/tenant-store.service.ts`
- `frontend/src/app/services/auth.service.ts` (vérifier intégration)
- `frontend/src/app/interceptors/tenant.interceptor.ts` (vérifier)
