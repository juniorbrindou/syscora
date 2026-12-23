#!/bin/bash
# backup.sh — Sauvegarde globale Syscora (DB PostgreSQL)
# Usage: backup.sh [label]
set -euo pipefail

LABEL="${1:-manual}"
TIMESTAMP=$(date +"%Y-%m-%d_%H-%M-%S")
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# -------- CONFIG --------
DB_BACKUP_DIR="${DB_BACKUP_DIR:-/var/www/backup/syscora/postgres}"
DB_BACKUP_KEEP_DAILY="${DB_BACKUP_KEEP_DAILY:-14}"

echo "========================================"
echo "💾 Sauvegarde Syscora — $TIMESTAMP [$LABEL]"
echo "========================================"

echo ""
echo "🗄️  Sauvegarde PostgreSQL via Docker..."
mkdir -p "$DB_BACKUP_DIR"

DB_DUMP_FILE="$DB_BACKUP_DIR/syscora_${LABEL}_${TIMESTAMP}.sql.gz"

# Se déplacer dans le dossier du projet pour exécuter docker compose
cd "$DIR"

# Dump de la base de données et compression
# Base principale puis base master (registre des sociétés), rotation séparée
for DB in syscora syscora_master; do
  DB_DUMP_FILE="$DB_BACKUP_DIR/${DB}_${LABEL}_${TIMESTAMP}.sql.gz"
  if ! docker compose exec -T db pg_dump -U syscora_user -d "$DB" | gzip > "$DB_DUMP_FILE"; then
    echo "  ❌ Échec de la sauvegarde de $DB !"
    rm -f "$DB_DUMP_FILE"
    exit 1
  fi
  echo "  ✅ DB sauvegardée : $DB_DUMP_FILE"

  EXCLUDE="syscora_master_*"
  [ "$DB" = "syscora_master" ] && EXCLUDE=""
  find "$DB_BACKUP_DIR" -name "${DB}_*.sql.gz" ! -name "$EXCLUDE" -type f \
    | sort | head -n -"$DB_BACKUP_KEEP_DAILY" | xargs -r rm -f
  echo "  🔄 Rotation : conservation des $DB_BACKUP_KEEP_DAILY dernières sauvegardes de $DB"
done

echo ""
echo "✅ Sauvegarde Syscora terminée à $(date)"
