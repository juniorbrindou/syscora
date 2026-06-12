#!/bin/sh
# backup-container.sh — Exécuté DANS le container backup (postgres:15-alpine)
# Variables d'env attendues : PGHOST, PGUSER, PGPASSWORD, PGDATABASE
set -eu

BACKUP_DIR="${BACKUP_DIR:-/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
mkdir -p "$BACKUP_DIR"

echo "=== Backup Syscora — $TIMESTAMP ==="

# Dump base principale
MAIN_FILE="$BACKUP_DIR/syscora_${TIMESTAMP}.sql.gz"
pg_dump -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE" | gzip > "$MAIN_FILE"
echo "  DB principale : $MAIN_FILE"

# Dump base master (si configurée)
if [ -n "${PGDATABASE_MASTER:-}" ]; then
  MASTER_FILE="$BACKUP_DIR/syscora_master_${TIMESTAMP}.sql.gz"
  pg_dump -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE_MASTER" | gzip > "$MASTER_FILE"
  echo "  DB master : $MASTER_FILE"
fi

# Rotation : suppression des fichiers > RETENTION_DAYS jours
find "$BACKUP_DIR" -name "syscora_*.sql.gz" -type f -mtime +"$RETENTION_DAYS" -delete
echo "  Rotation : rétention $RETENTION_DAYS jours appliquée"

echo "=== Backup terminé OK ==="
