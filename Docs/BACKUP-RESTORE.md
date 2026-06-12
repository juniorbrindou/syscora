# Backup & Restauration PostgreSQL — Syscora

## Stratégie

- **Fréquence :** quotidien à 02:00 UTC (cron dans le container `backup`)
- **Rétention :** 30 jours (variable `BACKUP_RETENTION_DAYS`)
- **Format :** `syscora_YYYYMMDD_HHMMSS.sql.gz` + `syscora_master_YYYYMMDD_HHMMSS.sql.gz`
- **Stockage :** volume Docker `backup_data` → monté sur `/backups`

> **Pièces jointes (Epic 7)** : les fichiers uploadés (justificatifs factures, écritures, devis, avoirs)
> vivent dans le volume `tenants_files_data` (`/app/data/tenants/<slug>/uploads/pieces_jointes/`).
> Ce volume doit être sauvegardé en plus des dumps SQL — un dump seul ne restaure pas les fichiers :
>
> ```bash
> docker run --rm -v syscora_tenants_files_data:/data -v "$(pwd)/backups:/out" \
>   alpine tar czf /out/tenants_files_$(date +%Y%m%d).tar.gz -C /data .
> ```

## Lancer un backup manuel

```bash
docker compose exec backup sh /usr/local/bin/backup.sh
```

Les fichiers sont déposés dans le volume `backup_data` :

```bash
docker compose exec backup ls -lh /backups/
```

## Vérifier l'espace disque

```bash
docker compose exec backup sh /usr/local/bin/../../../scripts/check_disk.sh /backups
```

Ou via l'API :

```bash
curl http://localhost:8005/health/disk
# {"status":"ok","free_gb":42.3,"used_pct":18.5,"total_gb":52.0}
```

## Procédure de restauration

### 1. Identifier le fichier à restaurer

```bash
docker compose exec backup ls -lht /backups/ | head -10
```

### 2. Restaurer la base principale

```bash
# Copier le fichier hors du container si nécessaire
docker compose cp backup:/backups/syscora_20260611_020001.sql.gz ./restore.sql.gz

# Restaurer sur la base de données cible
# ATTENTION : cette opération écrase toutes les données existantes
gunzip -c restore.sql.gz | docker compose exec -T db psql -U syscora_user -d syscora
```

### 3. Restaurer la base master (multi-tenant)

```bash
gunzip -c syscora_master_20260611_020001.sql.gz | \
  docker compose exec -T db psql -U syscora_user -d syscora_master
```

### 4. Vérifier après restauration

```bash
# Tester l'API
curl http://localhost:8005/health

# Vérifier l'accès aux données
docker compose exec db psql -U syscora_user -d syscora -c "SELECT COUNT(*) FROM users;"
```

## Restauration sur une base de test

Pour tester sans risquer les données de production :

```bash
# Créer une base temporaire
docker compose exec db psql -U syscora_user -c "CREATE DATABASE syscora_test;"

# Restaurer
gunzip -c syscora_20260611_020001.sql.gz | \
  docker compose exec -T db psql -U syscora_user -d syscora_test

# Supprimer après le test
docker compose exec db psql -U syscora_user -c "DROP DATABASE syscora_test;"
```

## Alertes disque

Le script `scripts/check_disk.sh` déclenche une alerte si :
- Espace libre < 2 Go  
- Utilisation disque > 80 %

À intégrer dans un cron hôte ou dans un pipeline de monitoring externe (Zabbix, Grafana).

## Variables d'environnement

| Variable | Défaut | Description |
|---|---|---|
| `BACKUP_RETENTION_DAYS` | `30` | Nombre de jours de rétention |
| `POSTGRES_USER` | `syscora_user` | Utilisateur PostgreSQL |
| `POSTGRES_PASSWORD` | — | Mot de passe PostgreSQL |
| `POSTGRES_DB` | `syscora` | Base principale |
| `POSTGRES_MASTER_DB` | `syscora_master` | Base multi-tenant master |
