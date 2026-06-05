# TICKET-087 — Tests isolation : vérification qu'aucun accès cross-tenant n'est possible

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Tests |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-083 |

## Contexte

L'isolation tenant est une propriété de sécurité critique. Un utilisateur du Tenant A ne doit jamais pouvoir accéder aux données du Tenant B, même en manipulant les headers ou en brute-forçant des IDs. Il faut une suite de tests dédiée à cette propriété d'isolation.

## Objectif

Créer `backend/tests/test_tenant_isolation.py` : suite de tests pytest vérifiant l'isolation stricte entre tenants sur tous les endpoints critiques.

## Critères d'acceptation

- [ ] Fixture `two_tenant_setup` : crée deux tenants (A et B) avec leurs DBs et users distincts
- [ ] Tests JWT cross-tenant :
  - JWT du Tenant A présenté sur endpoint avec header Tenant B → 401 ou 403
  - JWT avec `tenant` modifié (tenant B dans JWT tenant A) → rejeté (signature invalide)
- [ ] Tests isolation CRUD (pour chaque domaine critique) :
  - User Tenant A ne voit pas les factures de Tenant B (`GET /api/factures`)
  - User Tenant A ne peut pas modifier un tiers de Tenant B (`PUT /api/tiers/{id}`)
  - User Tenant A ne voit pas le plan comptable de Tenant B (`GET /api/pcg/comptes`)
  - User Tenant A ne voit pas les users de Tenant B (`GET /api/users`)
- [ ] Tests ID guessing : `GET /api/factures/1` sur Tenant A retourne la facture du Tenant A (id=1 propre au tenant)
- [ ] Test tenant suspendu : toutes les requêtes → 403 TENANT_SUSPENDED
- [ ] Test tenant inexistant : JWT avec tenant inexistant → 404 TENANT_NOT_FOUND
- [ ] Couverture minimum : 15 scénarios d'isolation

## Definition of Done

- Tous les tests d'isolation passent
- Intégré dans la CI GitHub Actions
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/tests/test_tenant_isolation.py` (nouveau)
- `.github/workflows/ci.yml` (ajout step tests isolation)
