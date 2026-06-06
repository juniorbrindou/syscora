# TICKET-097 — Backup automatisé par tenant (pg_dump + rotation)

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 4 — Industrialisation prod |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Infrastructure |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-079 |

## Contexte

En multi-tenant, chaque tenant a sa propre base de données. Les backups doivent être individuels par tenant (pas un dump global) pour permettre une restauration ciblée. Les backups doivent être stockés dans `tenants/{slug}/backups/` et suivre une politique de rétention (ex: 7 jours daily, 4 semaines weekly).

## Objectif

Créer `backend/scripts/backup_tenant.py` : script de backup PostgreSQL per-tenant avec rotation. Intégrer dans un cron Docker ou un scheduler FastAPI (APScheduler).

## Critères d'acceptation

- [ ] `backup_tenant.py` :
  - `backup_one(slug)` : `pg_dump` la DB tenant → `tenants/{slug}/backups/syscora_{slug}_{datetime}.sql.gz`
  - `backup_all()` : itère sur tous les tenants actifs dans la master DB
  - `rotate(slug, keep_daily=7, keep_weekly=4)` : supprime les anciens backups selon la politique
  - Durée et statut du backup loggés dans master DB (table `backup_log`)
- [ ] Schedule : exécutable via cron ou APScheduler (`BACKUP_SCHEDULE=0 2 * * *` — 2h du matin)
- [ ] CLI : `python cli_admin.py backup --slug cabinet-dupont` → backup immédiat d'un tenant
- [ ] CLI : `python cli_admin.py backup all` → backup tous les tenants
- [ ] Backup de la master DB inclus (sans rotation différente)
- [ ] Backup chiffré optionnel : `BACKUP_ENCRYPTION_KEY` env → chiffrement AES-256 avant stockage
- [ ] Restauration documentée dans le runbook (TICKET-099)
- [ ] Alert : si backup échoue → log d'erreur + email à l'opérateur (`ALERT_EMAIL` env)

## Definition of Done

- Backup fonctionnel sur un tenant de test
- Rotation opérationnelle (fichiers anciens supprimés)
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/scripts/backup_tenant.py` (nouveau)
- `backend/master_models.py` (table backup_log)
- `backend/cli_admin.py` (commande backup)
- `docker-compose.yml` (optionnel : service cron ou APScheduler dans l'API)
- `backend/.env.example` (BACKUP_SCHEDULE, BACKUP_ENCRYPTION_KEY, ALERT_EMAIL)
