# TICKET-153 — Backup PostgreSQL automatisé + monitoring disk

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Infrastructure |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Infrastructure / Backup |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 151 |

## Contexte

Sur le serveur de production `syscora.brindoujunior.com`, aucun backup automatisé de la base PostgreSQL n'est configuré. En cas de corruption, crash disque ou erreur humaine (DROP TABLE), toutes les données de comptabilité de tous les tenants sont perdues définitivement.

Les fichiers uploadés (logos, exports) dans `/app/data/tenants/` ne sont pas non plus sauvegardés (volume Docker `tenants_files_data`).

## Objectif

Mettre en place un système de backup automatisé `pg_dump` quotidien avec rétention 30 jours, et un monitoring de l'espace disque avec alerte email.

## Critères d'acceptation

### Service backup Docker
- [ ] Nouveau service `backup` dans `docker-compose.yml` basé sur `postgres:15-alpine`
- [ ] Script `scripts/backup.sh` créé : `pg_dump` des deux bases (`syscora` + `syscora_master`), compression gzip, nommage `syscora_YYYYMMDD_HHMMSS.sql.gz`
- [ ] Cron interne au container : exécution quotidienne à 02:00 UTC
- [ ] Rétention 30 jours : suppression automatique des fichiers > 30 jours
- [ ] Volume dédié `backup_data` monté sur `/backups`

### Monitoring disque
- [ ] Script `scripts/check_disk.sh` : alerte si espace disque < 20% ou < 2Go
- [ ] Alerte envoyée par email (via `email_service.py` FastAPI) ou loggée en CRITICAL
- [ ] Endpoint `GET /health/disk` ajouté à FastAPI : retourne `{status, free_gb, used_pct}`

### Restauration documentée
- [ ] Fichier `Docs/BACKUP-RESTORE.md` créé avec procédure de restauration pas à pas
- [ ] Commande de test de restauration documentée (restore sur DB test)

### Tests
- [ ] `docker-compose up backup` exécute le script et génère un fichier `.sql.gz`
- [ ] Fichier de backup non vide (> 1ko)

## Definition of Done

- Backup quotidien actif sur le serveur de production
- Procédure de restauration documentée et testée
- Monitoring disque avec alerte

## Fichiers impactés

- `docker-compose.yml` (ajout service backup)
- `scripts/backup.sh` (créer)
- `scripts/check_disk.sh` (créer)
- `backend/router_health.py` (créer ou étendre `/health`)
- `Docs/BACKUP-RESTORE.md` (créer)
