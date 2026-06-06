# TICKET-082 — Refactor seeders : paramétrisation par tenant

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Seeders |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-081 |

## Contexte

Le seeder actuel (`seeders/orchestrator.py` + `admin_seed.py`) initialise une seule base globale. En multi-tenant, chaque nouvelle DB tenant doit recevoir : son admin initial, les données de référence (plan comptable selon PCG ou SYSCOHADA, journaux, TVA), et optionnellement des données de démo. Le seeder doit être appelable par tenant, pas globalement.

## Objectif

Refactoriser l'orchestrateur de seeding pour qu'il soit paramétrisé par `(db_session, tenant_slug, plan, admin_email, admin_password, demo_data=False)`. Supprimer le seed global au démarrage de l'app.

## Critères d'acceptation

- [ ] `seed_all(db, tenant_slug, plan, admin_email, admin_password, demo_data=False)` — signature refactorisée
- [ ] `seed_admin_user(db, email, password)` — crée l'admin dans la DB tenant (pas la master)
- [ ] `seed_global_settings(db, plan)` — paramètre `plan` explicite (PCG ou SYSCOHADA)
- [ ] `PCGSeeder` et `SyscohadaSeeder` — inchangés (déjà paramétrés)
- [ ] `seed_journaux(db)`, `seed_tva(db)` — inchangés
- [ ] Données de démo (comptes analytiques, écritures) : séparées dans `seed_demo_data(db)`, appelées seulement si `demo_data=True`
- [ ] `main.py` : seed global au boot supprimé ; seed déclenché uniquement par `TenantRegistry.create_tenant()`
- [ ] `_seed_db()` dans `main.py` remplacé par un simple `check_master_db()` (s'assure que la master DB est initialisée)
- [ ] Tests : seeding de deux tenants avec plans différents → données isolées dans chaque DB

## Definition of Done

- Création d'un nouveau tenant via CLI déclenche le bon seed
- Aucune régression sur les seeders PCG/SYSCOHADA
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/seeders/orchestrator.py` (refactorisé)
- `backend/admin_seed.py` (refactorisé)
- `backend/main.py` (suppression seed global)
- `backend/tenant_registry.py` (appel seed à la création)
