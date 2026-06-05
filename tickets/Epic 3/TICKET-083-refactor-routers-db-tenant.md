# TICKET-083 — Refactor routers : sessions DB tenant-aware (21 routers)

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Routers |
| **Effort estimé** | XL |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-081, TICKET-082 |

## Contexte

Les 21 routers utilisent `db: Session = Depends(get_db)`. Après le refactoring de `database.py` (TICKET-081), `get_db` devient tenant-aware automatiquement. Cependant, certains routers ont des imports directs de `engine` ou `SessionLocal` qui doivent être supprimés. Les dépendances d'audit (`audit_service.py`) utilisent la session — elles restent compatibles.

## Objectif

Vérifier et valider que tous les routers fonctionnent correctement avec la nouvelle `get_db()` tenant-aware. Supprimer tout accès direct à `engine` ou `SessionLocal` dans les routers. S'assurer que les 21 routers ne leakent pas de données cross-tenant.

## Critères d'acceptation

- [ ] Audit complet des 21 routers : aucun import direct de `engine` ou `SessionLocal` global
- [ ] `router_auth.py` : login ne dépend plus de `get_db` globale pour valider le user (résolution via master DB pour superadmin, tenant DB pour users métier)
- [ ] `router_users.py` : CRUD users dans la DB tenant courante
- [ ] `router_parametres_societe.py` : `ParametresSociete` dans la DB tenant (id=1 par tenant)
- [ ] `router_pcg.py` : plan comptable dans la DB tenant (PCG ou SYSCOHADA selon seed initial)
- [ ] Tous les autres routers (comptes, axes, ecritures, grand_livre, tiers, factures, budgets, tresorerie, lettrage, periodes, rapports, analytique, paiements, revision_budget, dashboard, menu) : session DB from `get_db`
- [ ] Test d'isolation : requête Tenant A ne peut pas lire les données de Tenant B (même endpoint, même user si user existe dans les deux DBs)
- [ ] Tests de régression : suite pytest complète passe sur un tenant de test

## Definition of Done

- Tous les endpoints fonctionnent correctement avec isolation tenant
- Aucun accès cross-tenant possible
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/router_auth.py`
- `backend/router_users.py`
- `backend/router_parametres_societe.py`
- `backend/router_pcg.py`
- Tous les autres `backend/router_*.py` (18 fichiers) — vérification + correctifs mineurs
- `backend/audit_service.py` — vérification compatibilité
