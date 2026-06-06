# TICKET-088 — Tests E2E Playwright : scénarios multi-tenant

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / E2E |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-089, TICKET-087 |

## Contexte

Les tests E2E Playwright existants (TICKET-064) testent un seul tenant. Avec le multi-tenant, il faut valider le flux complet côté UI : login avec sélection de tenant, navigation isolée, logout et switch de tenant.

## Objectif

Étendre la suite Playwright avec des scénarios multi-tenant : login avec choix de société, isolation visuelle des données, comportement UI sur tenant suspendu.

## Critères d'acceptation

- [ ] Scenario `login-tenant-selection.spec.ts` :
  - User avec accès à deux tenants → sélecteur de société affiché
  - User avec un seul tenant → login direct sans sélecteur
  - Sélection Tenant A → dashboard Tenant A affiché
- [ ] Scenario `tenant-data-isolation.spec.ts` :
  - Login Tenant A → créer une facture → vérifier visible dans liste
  - Login Tenant B (même browser, nouvel onglet) → facture Tenant A non visible
- [ ] Scenario `tenant-suspended.spec.ts` :
  - Admin suspend Tenant A via API
  - User Tenant A tente login → message d'erreur "compte suspendu"
- [ ] Scenario `tenant-indicator.spec.ts` :
  - Tenant courant affiché dans le header/sidebar
  - Switch de tenant (si multi-tenant user) → indicateur mis à jour
- [ ] Tous les scénarios intégrés dans CI (`.github/workflows/playwright.yml`)

## Definition of Done

- Scénarios Playwright passent en local et en CI
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `frontend/tests/login-tenant-selection.spec.ts` (nouveau)
- `frontend/tests/tenant-data-isolation.spec.ts` (nouveau)
- `frontend/tests/tenant-suspended.spec.ts` (nouveau)
- `frontend/tests/tenant-indicator.spec.ts` (nouveau)
- `.github/workflows/playwright.yml` (mis à jour)
