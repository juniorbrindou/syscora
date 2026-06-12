# TICKET-143 — Fix boucle infinie refresh token dans l'intercepteur Angular

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Sécurité critique |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Frontend / Intercepteur |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Dans `frontend/src/app/interceptors/error.interceptor.ts`, lorsqu'une requête retourne 401, l'intercepteur tente un refresh du token via `/api/auth/refresh`. Problème : si c'est `/api/auth/refresh` lui-même qui retourne 401 (token expiré ou blacklisté), l'intercepteur tente à nouveau un refresh → **boucle infinie** de requêtes qui fait crasher le navigateur ou déclenche des alertes de rate limiting côté backend.

Même risque sur `/api/auth/login` : une 401 sur le login ne doit pas déclencher un refresh.

## Objectif

Ajouter un guard dans l'intercepteur pour ne jamais tenter un refresh sur les endpoints d'auth eux-mêmes. Ajouter aussi un `isRefreshing` flag pour éviter les requêtes parallèles de refresh.

## Critères d'acceptation

- [ ] `error.interceptor.ts` : si `req.url.includes('/auth/refresh')` → `throwError(() => err)` sans retry
- [ ] `error.interceptor.ts` : si `req.url.includes('/auth/login')` → `throwError(() => err)` sans retry
- [ ] Variable `isRefreshing = false` (BehaviorSubject ou signal) pour sérialiser les tentatives de refresh concurrentes
- [ ] Si refresh en cours et autre requête 401 : mettre en file d'attente et ré-exécuter après refresh (pattern standard)
- [ ] `console.warn` loggé lors de chaque échec de refresh (pour monitoring)
- [ ] Test Vitest : `error-interceptor.spec.ts` vérifie qu'un 401 sur `/auth/refresh` ne déclenche pas de nouveau refresh
- [ ] Test Vitest : deux requêtes simultanées avec 401 ne déclenchent qu'un seul appel refresh

## Definition of Done

- Aucune boucle infinie possible sur expiration de session
- Un seul appel `/auth/refresh` émis en cas de refresh concurrent
- Logs de refresh échec visibles en console dev

## Fichiers impactés

- `frontend/src/app/interceptors/error.interceptor.ts`
- `frontend/src/app/interceptors/error.interceptor.spec.ts` (créer ou mettre à jour)

## Implémentation suggérée

```typescript
// error.interceptor.ts
const AUTH_URLS = ['/auth/refresh', '/auth/login', '/auth/logout'];
private isRefreshing = false;
private refreshSubject = new BehaviorSubject<boolean>(false);

if (err.status === 401) {
  if (AUTH_URLS.some(url => req.url.includes(url))) {
    return throwError(() => err); // pas de retry sur les routes auth
  }
  if (this.isRefreshing) {
    return this.refreshSubject.pipe(
      filter(done => done),
      take(1),
      switchMap(() => next(req)),
    );
  }
  this.isRefreshing = true;
  // ... appel refresh ...
}
```
