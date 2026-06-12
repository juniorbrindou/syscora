# Architecture Epic 6 — Sécurité, Qualité & Infrastructure

**Version :** v6.0.0 · **Date :** 2026-06-11  
Audit source → résultats du 2026-06-11 (21 problèmes identifiés)

---

## 1. Gestion des secrets

### Décision : validation au démarrage + `.env.example`

**Problème** : `SECRET_KEY` par défaut hardcodée dans le code peut être utilisée en production sans
que personne ne s'en rende compte.

**Solution retenue** : `validate_production_config()` appelée dans le lifespan FastAPI.

```python
# config.py
def validate_production_config() -> None:
    _WEAK_KEYS = {
        "syscora-super-secret-key-change-this-in-production-2024",
        "syscora-dev-secret-change-in-production",
    }
    if IS_PRODUCTION and SECRET_KEY in _WEAK_KEYS:
        raise SystemExit("ERREUR CRITIQUE : SECRET_KEY non sécurisée en production. "
                         "Générez une clé avec : python -c \"import secrets; print(secrets.token_urlsafe(64))\"")
```

**Risque du correctif** : aucun en dev (IS_PRODUCTION=False). En prod, bloque le démarrage si non configuré — comportement voulu.

**Règle** : `.env` ne contient jamais de secrets réels dans le repo. `.env.example` est commité avec des placeholders `CHANGE_ME`.

---

## 2. Suppression sessionStorage tenant (Frontend)

### Décision : signals Angular en mémoire purs

**Problème** : `sessionStorage` est accessible par tout JS → vecteur XSS.

**Solution retenue** : `TenantStoreService` utilise des `signal<TenantInfo | null>` privés.
La réhydratation se fait via `/api/auth/me` appelé dans `AuthService.checkSession()` au démarrage de l'app.

```typescript
// tenant-store.service.ts
private _currentTenant = signal<TenantInfo | null>(null);
readonly currentTenant = this._currentTenant.asReadonly();

setTenant(t: TenantInfo | null): void {
  this._currentTenant.set(t); // jamais sessionStorage
}
```

**Risque** : Au rechargement de page, l'état tenant est perdu pendant ~200ms (appel `/auth/me`).
L'UI doit gérer ce cas avec un état `loading` initial — déjà en place dans `AuthService`.

---

## 3. Flux refresh token — avant/après

### Avant (problématique)

```
Requête → 401
  └─> intercepteur → appel /auth/refresh
        └─> si /auth/refresh retourne 401
              └─> intercepteur → appel /auth/refresh  ← BOUCLE INFINIE
```

### Après (corrigé)

```
Requête → 401
  ├─> si URL contient /auth/* → throwError() directement (pas de retry)
  ├─> si isRefreshing = true → mettre en attente sur refreshSubject
  └─> sinon → isRefreshing = true → appel /auth/refresh unique
        ├─> succès → isRefreshing = false → refreshSubject.next(true) → re-exécuter requêtes en attente
        └─> échec → isRefreshing = false → throwError() → logout
```

**Pattern implémenté** : BehaviorSubject `refreshSubject` pour sérialiser les requêtes concurrentes.

---

## 4. Atomicité transactions — stratégie fichier + DB

### Décision : rollback fichier sur échec DB

**Upload logo** : écriture disque → commit DB. Si commit échoue → `unlink(missing_ok=True)`.

```python
dest.write_bytes(data)
try:
    parametres.logo_url = token
    db.commit()
except Exception:
    dest.unlink(missing_ok=True)
    db.rollback()
    raise
```

**Création facture** : tout dans un `try/except` avec `db.rollback()`. Le numéro de facture généré
est annulé — la séquence peut avoir un "trou" (ECR-20260611-00003 → ECR-20260611-00005). Acceptable.

**Set permissions** : `db.flush()` après `delete()` avant les insertions garantit l'ordre d'exécution.

---

## 5. Cleanup subscriptions Angular

### Décision : `takeUntilDestroyed(destroyRef)`

Angular 16+ recommande `DestroyRef` + `takeUntilDestroyed()` plutôt que `ngOnDestroy` + `Subject`.

```typescript
private destroyRef = inject(DestroyRef);

ngOnInit(): void {
  this.api.getData()
    .pipe(takeUntilDestroyed(this.destroyRef))
    .subscribe(data => this.data.set(data));
}
```

**Chargements initiaux** : `forkJoin([...]).pipe(takeUntilDestroyed(this.destroyRef)).subscribe()`

---

## 6. Infrastructure Docker

### Décision : gunicorn + uvicorn workers

```dockerfile
CMD ["gunicorn", "main:app",
     "-w", "${WEB_CONCURRENCY:-4}",
     "-k", "uvicorn.workers.UvicornWorker",
     "--bind", "0.0.0.0:8000",
     "--timeout", "120",
     "--graceful-timeout", "30"]
```

**4 workers** : suffisant pour un SaaS à < 50 utilisateurs simultanés. Chaque worker = 1 process Python distinct → les exports longs ne bloquent pas les autres requêtes.

**Healthcheck** :
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 60s  # laisse le temps au seeder de finir
```

---

## 7. Nginx — sécurité multicouche

### Rate limiting : deux zones distinctes

```nginx
limit_req_zone $binary_remote_addr zone=api:10m rate=30r/s;    # API générale
limit_req_zone $binary_remote_addr zone=auth:10m rate=5r/m;    # Auth (plus restrictif)
```

La zone `auth` à 5 req/minute par IP protège contre le bruteforce de mots de passe
même si le rate limiter FastAPI est désactivé.

### Security headers

Tous les headers `X-Frame-Options`, `X-Content-Type-Options`, `CSP`, `Permissions-Policy`
sont ajoutés au niveau Nginx (pas FastAPI) pour qu'ils s'appliquent aussi aux assets Angular.

---

## 8. Backup PostgreSQL

### Décision : service Docker dédié + rétention 30j

Un container `backup` basé sur `postgres:15-alpine` exécute `pg_dump` via cron interne.
Les fichiers sont compressés (gzip) et nommés `syscora_YYYYMMDD_HHMMSS.sql.gz`.

**Rétention** : `find /backups -name "*.sql.gz" -mtime +30 -delete` dans le script.

**Test de restauration** : documenté dans `Docs/BACKUP-RESTORE.md`.

---

## Tableau des risques

| Correctif | Risque d'application | Mitigation |
|---|---|---|
| Validation SECRET_KEY | Bloque prod si clé non configurée | Documenté + test de démarrage |
| Suppression sessionStorage | Rechargement page = 200ms sans tenant | État `loading` initial dans AuthService |
| Fix refresh token | Requêtes concurrentes peuvent attendre | BehaviorSubject + timeout 5s max |
| gunicorn 4 workers | Consommation RAM × 4 | Resource limit 768M dans docker-compose |
| Rate limiting Nginx | Faux positifs sur IP partagées (bureaux) | Zone `api` généreuse (30r/s), zone `auth` seule restrictive |
| Backup quotidien | Espace disque | Rétention 30j + monitoring disk |
