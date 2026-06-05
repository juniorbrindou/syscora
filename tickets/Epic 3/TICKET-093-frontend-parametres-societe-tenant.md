# TICKET-093 — Frontend : paramètres société scopés par tenant

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 3 — Frontend multi-tenant |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend + Backend / Paramètres |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-083 |

## Contexte

La page `pages/parametres-societe/` et le router backend `router_parametres_societe.py` gèrent déjà les paramètres de la société (nom, adresse, SIRET, logo). Avec le multi-tenant, ces paramètres sont déjà naturellement isolés dans chaque DB tenant (table `parametres_societe`, id=1). Aucune modification de logique nécessaire, mais vérification et ajustements UX.

## Objectif

Vérifier que la page paramètres société fonctionne correctement dans le contexte multi-tenant. Ajouter l'affichage du plan comptable du tenant (PCG/SYSCOHADA) en lecture seule et un lien vers les paramètres de compte (slug, plan).

## Critères d'acceptation

- [ ] La page `/parametres-societe` fonctionne sans modification après TICKET-083 (DB tenant-aware)
- [ ] Ajout d'une section "Informations du compte" (lecture seule) :
  - Slug du tenant (ex: "cabinet-dupont")
  - Plan comptable actif (PCG ou SYSCOHADA)
  - Statut du tenant (active/trial) avec date d'expiration si trial
- [ ] Ces informations viennent de `GET /api/me/tenant-info` (nouveau endpoint léger)
- [ ] Backend `GET /api/me/tenant-info` : retourne le slug + plan depuis le JWT + master DB
- [ ] Logo société : upload vers `TenantFileService.get_uploads_dir(slug)/logo.{ext}` (refactor TICKET-084)
- [ ] Test : paramètres de Tenant A n'apparaissent pas sur Tenant B

## Definition of Done

- Page validée en multi-tenant
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `frontend/src/app/pages/parametres-societe/` (ajout section "Informations du compte")
- `backend/router_me.py` (nouveau endpoint `GET /me/tenant-info`)
- `backend/schemas.py` (TenantInfoResponse)
