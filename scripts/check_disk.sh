#!/bin/sh
# check_disk.sh — Alerte si espace disque critique
# Peut être exécuté depuis cron ou appelé par le service backup
set -eu

WARN_FREE_GB="${WARN_FREE_GB:-2}"
WARN_USED_PCT="${WARN_USED_PCT:-80}"

# Récupérer les stats de /backups (ou / si absent)
TARGET="${1:-/backups}"
[ -d "$TARGET" ] || TARGET="/"

USED=$(df "$TARGET" | tail -1 | awk '{print $5}' | tr -d '%')
AVAIL_KB=$(df "$TARGET" | tail -1 | awk '{print $4}')
AVAIL_GB=$(echo "$AVAIL_KB" | awk '{printf "%.1f", $1/1048576}')

echo "Disque $TARGET : ${USED}% utilisé — ${AVAIL_GB} Go libres"

if [ "$USED" -ge "$WARN_USED_PCT" ]; then
  echo "AVERTISSEMENT : utilisation disque ${USED}% >= ${WARN_USED_PCT}%"
  exit 1
fi

AVAIL_INT=$(echo "$AVAIL_GB" | awk '{print int($1)}')
if [ "$AVAIL_INT" -lt "$WARN_FREE_GB" ]; then
  echo "AVERTISSEMENT : espace libre ${AVAIL_GB} Go < ${WARN_FREE_GB} Go"
  exit 1
fi

echo "OK"
