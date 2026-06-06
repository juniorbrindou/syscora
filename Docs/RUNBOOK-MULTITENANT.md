# Runbook — Syscora Multi-Tenant v3.0.0

## Prérequis

- PostgreSQL 15+ accessible (local ou RDS)
- Python 3.11+ avec `pip install -r requirements.txt`
- Variables d'environnement dans `backend/.env`

## Variables d'environnement

```env
# DB maître (registre des tenants)
DATABASE_URL=postgresql://user:pass@localhost:5432/syscora_default
MASTER_DATABASE_URL=postgresql://user:pass@localhost:5432/syscora_master

# JWT
SECRET_KEY=<clé-aléatoire-256-bits>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Super-admin initial (créé au premier démarrage)
SUPERADMIN_EMAIL=superadmin@syscora.io
SUPERADMIN_INITIAL_PASSWORD=<mot-de-passe-fort>

# Fichiers par tenant
TENANTS_FILES_ROOT=/data/tenants

# Pool DB
TENANT_DB_POOL_SIZE=5
TENANT_DB_MAX_OVERFLOW=10

# Logging
LOG_FORMAT=json    # ou "" pour texte lisible
```

## Premier démarrage

```bash
# 1. Créer la base maître
createdb syscora_master

# 2. Démarrer l'API (initialise automatiquement la master DB + super-admin)
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000

# 3. Créer le premier tenant via CLI
python cli_admin.py tenant-create \
  --name "Cabinet Demo" \
  --slug "cabinet-demo" \
  --plan PCG \
  --admin-email admin@cabinet-demo.com \
  --demo-data
```

## Gestion des tenants

```bash
# Lister tous les tenants
python cli_admin.py tenant-list

# Informations sur un tenant
python cli_admin.py tenant-info --slug cabinet-demo

# Suspendre (coupe l'accès sans supprimer les données)
python cli_admin.py tenant-suspend --slug cabinet-demo

# Réactiver
python cli_admin.py tenant-activate --slug cabinet-demo
```

## Migration depuis v2 (mono-tenant → multi-tenant)

```bash
# Vérifier d'abord sans appliquer
python scripts/migrate_to_multitenant.py --dry-run

# Appliquer la migration
python scripts/migrate_to_multitenant.py --slug default
```

La commande enregistre l'ancienne base `DATABASE_URL` comme tenant `default` dans la master DB et initialise les répertoires de fichiers.

## Backup

```bash
# Backup de tous les tenants
python cli_admin.py backup

# Backup d'un seul tenant
python cli_admin.py backup --slug cabinet-demo
```

Les sauvegardes sont écrites dans `{TENANTS_FILES_ROOT}/{slug}/backups/` au format `pg_dump --format=custom`.

### Restaurer un backup

```bash
pg_restore \
  --host localhost --port 5432 \
  --username user \
  --dbname syscora_cabinet_demo \
  /data/tenants/cabinet-demo/backups/cabinet-demo_20260605_120000.pgdump
```

## Docker Compose

```bash
# Démarrage complet (API + frontend + DB)
docker-compose up -d --build

# Logs API temps réel
docker-compose logs -f api

# Accès CLI dans le conteneur
docker-compose exec api python cli_admin.py tenant-list
```

## Structure des fichiers par tenant

```
{TENANTS_FILES_ROOT}/
└── {slug}/
    ├── pdfs/       # PDFs générés
    ├── exports/    # Exports CSV/Excel
    ├── uploads/    # Fichiers importés par l'utilisateur
    └── backups/    # Dumps PostgreSQL
```

## Super-admin UI

Accessible à `https://votre-domaine/superadmin` — interface de gestion des tenants (créer, suspendre, activer).

> **Note** : L'authentification super-admin via JWT dédié sera ajoutée en TICKET-091 phase suivante. En attendant, l'accès est non protégé et doit être restreint au niveau réseau (pare-feu, VPN).

## Monitoring

### Health check

```bash
curl http://localhost:8000/health
# {"status": "ok", "version": "3.0.0"}
```

### Logs JSON (en production)

```bash
docker-compose logs api --since 1h | jq 'select(.tenant != "-") | {tenant, path, status_code, duration_ms}'
```

### Métriques Prometheus

À activer via TICKET-100. Endpoint prévu : `GET /metrics`.

## Incidents fréquents

### Tenant inaccessible (403)

Vérifier le statut du tenant :
```bash
python cli_admin.py tenant-info --slug <slug>
```
Si `suspended` ou `archived`, réactiver :
```bash
python cli_admin.py tenant-activate --slug <slug>
```

### Erreur "engine not found" au démarrage

La master DB n'est pas initialisée ou le tenant n'est pas enregistré. Exécuter :
```bash
python cli_admin.py migrate --slug <slug>
```

### Login retourne une liste vide de tenants

L'email n'est associé à aucun tenant dans `user_tenant_map`. Vérifier :
```sql
-- Dans syscora_master
SELECT * FROM user_tenant_map WHERE email = 'user@example.com';
```

Pour associer manuellement :
```bash
python -c "
from master_database import MasterSessionLocal, init_master_db
from seeders.master_seed import register_user_tenant
init_master_db()
db = MasterSessionLocal()
register_user_tenant(db, 'user@example.com', 'mon-tenant')
db.commit()
db.close()
"
```
