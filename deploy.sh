#!/bin/bash
# =============================================================================
#  deploy.sh — Script de déploiement automatique Syscora
#  Usage : ./deploy.sh [--clean] [--skip-migrations] [--email you@example.com] [--help]
# =============================================================================

set -e  # Arrête le script si une commande échoue

# ── Couleurs ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# ── Configuration ─────────────────────────────────────────────────────────────
PROJECT_DIR="/var/www/syscora/syscora_dev"
GIT_BRANCH="main"
CLEAN_INSTALL=""
SKIP_MIGRATIONS=false
DEPLOY_DATE=$(date '+%Y-%m-%d_%H-%M-%S')
LOG_FILE="$PROJECT_DIR/logs/deploy_${DEPLOY_DATE}.log"
LATEST_LOG="$PROJECT_DIR/logs/deploy_latest.log"

# api/web tournent en PM2 (pas Docker) — db reste en Docker sur 127.0.0.1:5434.
# Ces valeurs DOIVENT rester synchronisées avec ecosystem.config.js (env.DATABASE_URL)
# et docker-compose.yml (port exposé du service db).
DB_HOST="127.0.0.1"
DB_PORT="5434"
DB_USER="syscora_user"
DB_PASS="syscora_pass"
DB_NAME="syscora"
DATABASE_URL="postgresql://${DB_USER}:${DB_PASS}@${DB_HOST}:${DB_PORT}/${DB_NAME}"

# ── Email ────────────────────────────────────────────────────────────────────
# Modifiez cette adresse pour recevoir les rapports de déploiement
MAIL_TO="225juniorbrindou@gmail.com"
MAIL_FROM="225juniorbrindou@gmail.com"
SITE_URL="https://syscora.brindoujunior.com"

# ── Fonctions utilitaires ─────────────────────────────────────────────────────
mkdir -p "$PROJECT_DIR/logs"
log()     { echo -e "${BLUE}[$(date '+%H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"; }
success() { echo -e "${GREEN}[$(date '+%H:%M:%S')] ✓ $1${NC}" | tee -a "$LOG_FILE"; }
warn()    { echo -e "${YELLOW}[$(date '+%H:%M:%S')] ⚠ $1${NC}" | tee -a "$LOG_FILE"; }
step()    { echo -e "\n${BOLD}${CYAN}━━━ $1 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}" | tee -a "$LOG_FILE"; }

# ── Envoi email ───────────────────────────────────────────────────────────────
send_mail_report() {
  local STATUS="$1"  # "SUCCESS" ou "FAILURE"
  local REASON="$2"  # Message d'erreur si échec

  # Nettoyer les codes ANSI pour un email lisible
  local CLEAN_LOG
  CLEAN_LOG=$(sed 's/\x1B\[[0-9;]*[mK]//g' "$LOG_FILE" 2>/dev/null || echo "(log indisponible)")

  if [ "$STATUS" = "SUCCESS" ]; then
    local SUBJECT="[Syscora] Deploiement REUSSI - $DEPLOY_DATE"
    local HEADER="Le deploiement de Syscora s'est termine avec succes."
  else
    local SUBJECT="[Syscora] ECHEC du deploiement - $DEPLOY_DATE"
    local HEADER="Le deploiement de Syscora a ECHOUE.\nErreur : $REASON"
  fi

  # Corps du message
  local BODY
  BODY=$(printf '%s\n' \
    "======" \
    "  RAPPORT DE DEPLOIEMENT SYSCORA" \
    "  Date    : $DEPLOY_DATE" \
    "  Site    : $SITE_URL" \
    "  Statut  : $STATUS" \
    "======" \
    "" \
    "$HEADER" \
    "" \
    "-------------- LOGS COMPLETS -------------------" \
    "" \
    "$CLEAN_LOG" \
    "" \
    "------------------------------------------------" \
    "Log archive sur le serveur : $LOG_FILE"
  )

  # Envoi via mail (utilise Postfix en backend)
  echo "$BODY" | mail \
    -s "$SUBJECT" \
    -a "From: Syscora Deploy <$MAIL_FROM>" \
    -a "Content-Type: text/plain; charset=UTF-8" \
    "$MAIL_TO"

  echo -e "${BLUE}📧 Rapport envoyé à : $MAIL_TO${NC}"
}

# ── Gestion des erreurs avec email ────────────────────────────────────────────
error() {
  echo -e "${RED}[$(date '+%H:%M:%S')] ✗ ERREUR : $1${NC}" | tee -a "$LOG_FILE"
  send_mail_report "FAILURE" "$1"
  exit 1
}

# ── Aide ──────────────────────────────────────────────────────────────────────
show_help() {
  echo -e "${BOLD}Usage : ./deploy.sh [OPTIONS]${NC}"
  echo ""
  echo "Options :"
  echo "  --clean                Installation propre des dépendances (pip --no-cache-dir, npm ci)"
  echo "  --skip-migrations      Ne lance pas les migrations Alembic"
  echo "  --email adresse@x.com  Surcharge l'adresse email destinataire"
  echo "  --help                 Affiche cette aide"
  echo ""
  echo "Exemples :"
  echo "  ./deploy.sh                      # Déploiement standard"
  echo "  ./deploy.sh --clean              # Installation propre (nouvelles dépendances)"
  echo "  ./deploy.sh --skip-migrations    # Déploiement sans migrations"
  exit 0
}

# ── Parsing des arguments ─────────────────────────────────────────────────────
for arg in "$@"; do
  case $arg in
    --clean)             CLEAN_INSTALL="1" ;;
    --skip-migrations)   SKIP_MIGRATIONS=true ;;
    --email)            shift; MAIL_TO="$1" ;;
    --email=*)          MAIL_TO="${arg#--email=}" ;;
    --help)             show_help ;;
    *) warn "Argument inconnu : $arg. Utilisez --help pour l'aide." ;;
  esac
done

# ═════════════════════════════════════════════════════════════════════════════
#  DÉBUT DU DÉPLOIEMENT
# ═════════════════════════════════════════════════════════════════════════════

echo "" | tee -a "$LOG_FILE"
echo -e "${BOLD}${CYAN}══════════════════════${NC}" | tee -a "$LOG_FILE"
echo -e "${BOLD}${CYAN}║     🚀  DÉPLOIEMENT SYSCORA           ${NC}" | tee -a "$LOG_FILE"
echo -e "${BOLD}${CYAN}║     $(date '+%d/%m/%Y %H:%M:%S')       ${NC}" | tee -a "$LOG_FILE"
echo -e "${BOLD}${CYAN}══════════════════════${NC}" | tee -a "$LOG_FILE"

# ── Aller dans le répertoire projet ───────────────────
cd "$PROJECT_DIR" || error "Impossible d'accéder à $PROJECT_DIR"

# ───────────────────
step "ÉTAPE 1/5 — Pull Git (branche: $GIT_BRANCH)"
# ───────────────────

CURRENT_COMMIT=$(git rev-parse HEAD 2>/dev/null || echo "inconnu")
log "Commit actuel : $CURRENT_COMMIT"

git fetch origin "$GIT_BRANCH" || error "Impossible de fetch la branche $GIT_BRANCH"
git pull origin "$GIT_BRANCH" || error "Impossible de pull depuis origin/$GIT_BRANCH"

NEW_COMMIT=$(git rev-parse HEAD 2>/dev/null || echo "inconnu")
log "Nouveau commit  : $NEW_COMMIT"

if [ "$CURRENT_COMMIT" = "$NEW_COMMIT" ]; then
  warn "Aucune modification détectée dans le code. Le déploiement continue quand même."
fi

success "Pull terminé"

# ───────────────────
step "ÉTAPE 2/5 — Installation des dépendances (backend + frontend)"
# ───────────────────

log "Vérification de la base de données (Docker : db + backup)..."
docker compose up -d db backup || error "Impossible de démarrer db/backup"

log "Installation des dépendances backend (venv)..."
if [ ! -x "$PROJECT_DIR/backend/venv/bin/pip" ]; then
  log "Création du venv Python..."
  python3 -m venv "$PROJECT_DIR/backend/venv" || error "Échec de création du venv"
fi
if [ -n "$CLEAN_INSTALL" ]; then
  "$PROJECT_DIR/backend/venv/bin/pip" install --no-cache-dir -q -r "$PROJECT_DIR/backend/requirements.txt" || error "Échec de l'installation des dépendances backend"
else
  "$PROJECT_DIR/backend/venv/bin/pip" install -q -r "$PROJECT_DIR/backend/requirements.txt" || error "Échec de l'installation des dépendances backend"
fi
success "Dépendances backend installées"

log "Installation des dépendances frontend (npm)..."
if [ -n "$CLEAN_INSTALL" ]; then
  (cd "$PROJECT_DIR/frontend" && npm ci) || error "Échec de l'installation des dépendances frontend"
else
  (cd "$PROJECT_DIR/frontend" && npm install) || error "Échec de l'installation des dépendances frontend"
fi
success "Dépendances frontend installées"

# ───────────────────
step "ÉTAPE 3/5 — Migrations Alembic"
# ───────────────────

if [ "$SKIP_MIGRATIONS" = true ]; then
  warn "Migrations ignorées (--skip-migrations)"
else
  # Détection : si alembic_version n'existe pas, la base a été créée manuellement
  # → on stampe head pour synchroniser sans ré-appliquer les migrations existantes
  ALEMBIC_TABLE_EXISTS=$(PGPASSWORD="$DB_PASS" psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -tAc \
    "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='alembic_version';" 2>/dev/null || echo "0")

  if [ "$ALEMBIC_TABLE_EXISTS" = "0" ]; then
    warn "Table alembic_version absente — la base a été créée sans Alembic."
    log "Stamping de la révision head pour synchroniser Alembic..."
    (cd "$PROJECT_DIR/backend" && DATABASE_URL="$DATABASE_URL" venv/bin/alembic stamp head) || error "Échec du stamp Alembic"
    success "Alembic synchronisé avec la base existante (stamp head)"
  else
    log "État actuel des migrations :"
    (cd "$PROJECT_DIR/backend" && DATABASE_URL="$DATABASE_URL" venv/bin/alembic current) 2>/dev/null || warn "Impossible de lire l'état Alembic"

    log "Application des nouvelles migrations (alembic upgrade head)..."
    (cd "$PROJECT_DIR/backend" && DATABASE_URL="$DATABASE_URL" venv/bin/alembic upgrade head) || error "Échec des migrations Alembic"
    success "Migrations appliquées avec succès"
  fi
fi

# ────
step "ÉTAPE 4/5 — Build frontend + redémarrage PM2"
# ────

log "Build du frontend (Angular, production)..."
(cd "$PROJECT_DIR/frontend" && npm run build) || error "Échec du build frontend"
success "Frontend buildé"

log "Redémarrage des process PM2 (syscora_api, syscora_web)..."
pm2 startOrReload "$PROJECT_DIR/ecosystem.config.js" || error "Échec du redémarrage PM2"

log "Attente du démarrage des services (8s)..."
sleep 8

success "Process PM2 redémarrés"

# ────
step "ÉTAPE 5/5 — Vérification"
# ────

log "État des process PM2 :"
pm2 list

echo ""

# Vérification API (la route health est /health, pas /api/health)
log "Test de l'API backend..."
API_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8005/health 2>/dev/null || echo "000")
if [ "$API_STATUS" = "200" ]; then
  success "API backend OK (HTTP $API_STATUS)"
else
  warn "API backend répond HTTP $API_STATUS (vérifiez les logs : pm2 logs syscora_api)"
fi

# Vérification Frontend
log "Test du frontend..."
FRONT_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8085 2>/dev/null || echo "000")
if [ "$FRONT_STATUS" = "200" ]; then
  success "Frontend OK (HTTP $FRONT_STATUS)"
else
  warn "Frontend répond HTTP $FRONT_STATUS (vérifiez les logs : pm2 logs syscora_web)"
fi

# ═════════════════════════════════════════════════════════════════════════════
echo "" | tee -a "$LOG_FILE"
echo -e "${BOLD}${GREEN}║   ✅  DÉPLOIEMENT TERMINÉ AVEC SUCCÈS   ${NC}" | tee -a "$LOG_FILE"
echo -e "${BOLD}${GREEN}║   🌐  https://syscora.brindoujunior.com ${NC}" | tee -a "$LOG_FILE"
echo -e "${BLUE}📄 Log archivé : $LOG_FILE${NC}" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

# Créer un lien symbolique vers le dernier log
ln -sf "$LOG_FILE" "$LATEST_LOG"

# Envoi du rapport par email
send_mail_report "SUCCESS"
