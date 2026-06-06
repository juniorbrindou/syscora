#!/bin/bash
# restore.sh — Restauration de la base de données Syscora
# Usage: restore.sh [-y|--yes] [chemin_du_backup.sql.gz]
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB_BACKUP_DIR="/var/www/backup/syscora/postgres"

echo "========================================"
echo "⚡ Restauration de la base Syscora"
echo "========================================"

FORCE=false
BACKUP_FILE=""

# Analyse des arguments
while [[ $# -gt 0 ]]; do
  case "$1" in
    -y|--yes)
      FORCE=true
      shift
      ;;
    *)
      if [[ -z "$BACKUP_FILE" ]]; then
        BACKUP_FILE="$1"
      else
        echo "❌ Argument invalide : $1"
        exit 1
      fi
      shift
      ;;
  esac
done

# Trouver le fichier de sauvegarde à restaurer si non spécifié
if [[ -z "$BACKUP_FILE" ]]; then
  echo "Recherche de la sauvegarde la plus récente..."
  LATEST_BACKUP=$(find "$DB_BACKUP_DIR" -name "syscora_*.sql.gz" -type f 2>/dev/null | sort | tail -n 1 || true)
  if [[ -z "$LATEST_BACKUP" ]]; then
    echo "❌ Aucune sauvegarde trouvée dans $DB_BACKUP_DIR"
    exit 1
  fi
  BACKUP_FILE="$LATEST_BACKUP"
fi

if [[ ! -f "$BACKUP_FILE" ]]; then
  echo "❌ Le fichier de sauvegarde n'existe pas : $BACKUP_FILE"
  exit 1
fi

echo "Sauvegarde sélectionnée : $BACKUP_FILE"

if [[ "$FORCE" != "true" ]]; then
  echo "⚠️  ATTENTION : Cette opération va écraser les données actuelles de la base Syscora !"
  read -p "Voulez-vous continuer ? (y/N) " -n 1 -r
  echo
  if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Opération annulée."
    exit 0
  fi
fi

cd "$DIR"

echo "🧹 Nettoyage de la base de données actuelle (Drop public schema)..."
docker compose exec -T db psql -U syscora_user -d syscora -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public; GRANT ALL ON SCHEMA public TO syscora_user; GRANT ALL ON SCHEMA public TO public;"

echo "📥 Importation de la sauvegarde..."
if gunzip -c "$BACKUP_FILE" | docker compose exec -T db psql -U syscora_user -d syscora; then
  echo "  ✅ Restauration réussie !"
else
  echo "  ❌ Échec de la restauration !"
  exit 1
fi

echo ""
echo "✅ Restauration Syscora terminée à $(date)"
