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
if docker compose exec -T db pg_dump -U syscora_user -d syscora | gzip > "$DB_DUMP_FILE"; then
  echo "  ✅ DB sauvegardée : $DB_DUMP_FILE"
  
  # Rotation : garder uniquement les N dernières sauvegardes
  find "$DB_BACKUP_DIR" -name "syscora_*.sql.gz" -type f | sort | head -n -"$DB_BACKUP_KEEP_DAILY" | xargs -r rm -f
  echo "  🔄 Rotation : conservation des $DB_BACKUP_KEEP_DAILY dernières sauvegardes DB"
else
  echo "  ❌ Échec de la sauvegarde DB !"
  exit 1
fi

echo ""
echo "✅ Sauvegarde Syscora terminée à $(date)"
