# Changelog v6.0.0 — Sécurité, Qualité & Infrastructure

**Date de release :** 2026-06-12  
**Scope :** 17 tickets (TICKET-139 → TICKET-155) · Epic 6

---

## Sécurité critique (P1)

### TICKET-141 — Validation SECRET_KEY au démarrage
- `backend/config.py` : fonction `validate_production_config()` avec `_WEAK_KEYS` frozenset
- Blocage `sys.exit(1)` si SECRET_KEY faible ou vide en production
- `backend/.env.example` créé avec tous les placeholders `CHANGE_ME`
- Tests : `test_config_security.py` (6 cas)

### TICKET-142 — Suppression sessionStorage tenant
- `frontend/src/app/services/tenant-store.service.ts` : réécriture en signals purs
- Suppression de `SESSION_KEY`, `localStorage`, `sessionStorage`
- Vecteur XSS `sessionStorage` éliminé

### TICKET-143 — Fix boucle infinie refresh token
- `frontend/src/app/interceptors/error.interceptor.ts` : guard `AUTH_URLS`
- Prévient la boucle infinie sur `/auth/refresh`, `/auth/login`, `/auth/logout`
- Tests : `error.interceptor.spec.ts` (3 cas)

### TICKET-144 — PermissionChecker sur routes factures/avoirs/relances
- `backend/routers/facturation/factures.py` : `_require_read` et `_require_write`
- Remplacement de `get_current_user` par `PermissionChecker(Permission.X)`
- Tests : `test_permissions_factures.py` (3 cas)

---

## Qualité backend (P2)

### TICKET-145 — Atomicité transactions DB
- Logo : try/except `write_bytes` → rollback + unlink si échec DB commit
- Factures : try/except global avec `db.rollback()`
- Permissions : `db.flush()` après DELETE, avant INSERT
- Tests : `test_atomicite_transactions.py` (5 classes)

### TICKET-146 — Scrubbing données sensibles dans les logs
- `backend/logging_config.py` : `SensitiveDataFilter` avec regex `password|token|secret|key`
- `_scrub_path()` + troncature à 200 caractères
- Tests : `test_logging_security.py` (6 cas)

### TICKET-147 — Limites pagination et export
- `backend/export_service.py` : `check_export_limit()` → HTTP 413 au-delà de 10 000 lignes
- Avertissement log à 5 000 lignes
- Tests : `test_pagination_limits.py` (6 cas)

---

## Qualité frontend (P2/P3)

### TICKET-148 — Cleanup subscriptions takeUntilDestroyed
- `shell.ts`, `ecritures.ts`, `exercices.ts`, `factures.ts` : pattern `takeUntilDestroyed(destroyRef)`
- Prévention des memory leaks sur composants détruits

### TICKET-149 — forkJoin + validation reactive forms
- `ecritures.ts` : 4 appels séquentiels → `forkJoin` parallèle
- `factures.ts` : 3 data-refs en forkJoin dans `ngOnInit()`
- Guard NaN sur `compteId`, `axeId`

### TICKET-150 — Refactor factures.ts en composants modulaires
- Extraction de 3 composants standalone depuis `factures.ts` (1270 lignes) :
  - `components/avoir-modal/avoir-modal.ts`
  - `components/paiement-modal/paiement-modal.ts`
  - `components/facture-form/facture-form.ts`
- Orchestrateur `factures.ts` réduit à 295 lignes
- 3 fichiers spec créés

---

## Infrastructure (P1/P2)

### TICKET-151 — Docker healthchecks + resource limits + gunicorn
- `docker-compose.yml` : healthchecks sur `api` (`/health`) et `web`, resource limits
- `backend/Dockerfile` : remplacement uvicorn par gunicorn 4 workers
- `backend/requirements.txt` : ajout `gunicorn>=22.0.0`

### TICKET-152 — Nginx rate limiting + timeouts + security headers
- `frontend/nginx-rate-limit.conf` : zones `api:30r/s`, `auth:5r/m`
- `frontend/nginx.conf` : `limit_req` zones, timeouts proxy, `X-Frame-Options: DENY`, `Permissions-Policy`
- Réponse 429 JSON personnalisée

### TICKET-153 — Backup PostgreSQL automatisé
- `scripts/backup-container.sh` : `pg_dump` gzippé, rétention 30 jours
- `scripts/check_disk.sh` : alerte si < 2 Go libre ou > 80% utilisé
- `docker-compose.yml` : service `backup` avec cron 02:00 UTC
- `backend/main.py` : endpoint `GET /health/disk`
- `Docs/BACKUP-RESTORE.md` : procédure restauration complète

---

## Tests & Release (P2/P3)

### TICKET-154 — Tests sécurité pytest + E2E
- `backend/tests/test_epic6_security.py` : 15 tests couvrant 141/144/145/146/147/153
- `frontend/e2e/security-permissions.spec.ts` : 6 specs Playwright

### TICKET-155 — Tag v6.0.0 & documentation
- `CLAUDE.md` : Epic 6 marquée livrée
- `tickets/STATUS.md` : 17/17 tickets ✅
- `tickets/Epic 6/README.md` : statut final
- `Docs/CHANGELOG-v6.md` : ce fichier

---

## Statistiques

| Indicateur | Valeur |
|---|---|
| Tickets Epic 6 | 17/17 |
| Fichiers modifiés | ~35 |
| Tests ajoutés (pytest) | 40+ |
| Tests ajoutés (Playwright) | 6 |
| Vulnérabilités corrigées | 4 (P1) |
| Memory leaks corrigées | 6 composants |
| Lignes factures.ts → composants | 1270 → 295 |
