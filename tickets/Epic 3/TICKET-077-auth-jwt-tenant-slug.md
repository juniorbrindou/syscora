# TICKET-077 — Refactor auth : JWT payload inclut tenant_slug

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 1 — Fondation tenant |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Auth |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-076 |

## Contexte

Le JWT actuel contient `{"sub": "user_id", "exp": ..., "type": "access"}`. Pour router chaque requête vers la bonne DB tenant, le `tenant_slug` doit être présent dans le JWT. Cela évite une requête master DB supplémentaire à chaque appel pour résoudre le tenant depuis l'user.

## Objectif

Modifier `backend/auth.py` pour inclure `tenant_slug` dans le payload JWT. Adapter le login pour demander le tenant au moment de l'authentification. Adapter `get_current_user` pour exposer le tenant courant.

## Critères d'acceptation

- [ ] Payload JWT étendu : `{"sub": "42", "tenant": "cabinet-dupont", "exp": ..., "type": "access"}`
- [ ] `create_access_token(user_id, tenant_slug)` — signature mise à jour
- [ ] `create_refresh_token(user_id, tenant_slug)` — idem
- [ ] `get_current_user(token)` retourne maintenant `(User, tenant_slug)` ou un objet `CurrentUser` enrichi
- [ ] Dépendance `get_current_tenant_slug(token)` disponible pour l'injection dans les routers
- [ ] Login : le corps de requête accepte `tenant_slug` (optionnel si utilisateur appartient à un seul tenant, obligatoire si multi)
- [ ] Si `tenant_slug` absent au login + user multi-tenant → réponse 200 avec liste des tenants accessibles (pas de JWT émis, forcer sélection)
- [ ] Tokens existants (format ancien) rejetés avec 401 INVALID_TOKEN_FORMAT
- [ ] Blacklist adaptée : `BlacklistedToken` reste dans master DB (tokens sont cross-tenant)

## Definition of Done

- Auth fonctionne end-to-end avec tenant dans JWT
- Tests `test_auth.py` mis à jour et passent
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/auth.py`
- `backend/router_auth.py` (endpoint login étendu)
- `backend/schemas.py` (LoginRequest ajout tenant_slug optionnel, nouveau TenantListResponse)
- `backend/tests/test_auth.py`
