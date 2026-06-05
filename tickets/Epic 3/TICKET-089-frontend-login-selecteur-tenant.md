# TICKET-089 — Frontend login : sélecteur de société (multi-tenant user)

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 3 — Frontend multi-tenant |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / Auth |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-077 |

## Contexte

Le endpoint `/api/auth/login` retourne maintenant soit un JWT (user mono-tenant) soit une liste de tenants accessibles (user multi-tenant). La page de login doit gérer les deux cas : connexion directe si un seul tenant, sélecteur de société si plusieurs.

## Objectif

Modifier `pages/login/` pour gérer le flux multi-tenant : étape 1 (email + password) → étape 2 si multi-tenant (sélection société) → JWT émis et redirection dashboard.

## Critères d'acceptation

- [ ] Étape 1 : formulaire email + password inchangé
- [ ] Si la réponse contient `tenants: [...]` (et pas de JWT) : affichage d'une liste de sociétés disponibles (nom, plan comptable, statut)
- [ ] Étape 2 : click sur une société → POST `/api/auth/login` avec `tenant_slug` → JWT émis → redirection `/dashboard`
- [ ] Si un seul tenant : pas de sélecteur, connexion directe (comportement actuel préservé)
- [ ] Message d'erreur tenant suspendu : "Votre accès à cette société est suspendu. Contactez votre administrateur."
- [ ] Accessibilité : navigation clavier dans la liste des sociétés
- [ ] Design cohérent avec la page login existante (pas de refonte, juste ajout du step)
- [ ] `AuthService` : nouvelle méthode `selectTenant(slug)` → stocke slug dans signal
- [ ] `api.service.ts` : méthode `loginWithTenant(email, password, tenant_slug?)` → gère les deux cas

## Definition of Done

- Flux multi-tenant fonctionnel en local avec deux tenants de test
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `frontend/src/app/pages/login/login.ts` (+ template)
- `frontend/src/app/services/auth.service.ts`
- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts` (type TenantInfo)
