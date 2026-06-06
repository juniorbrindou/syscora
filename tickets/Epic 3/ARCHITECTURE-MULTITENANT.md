# Architecture Multi-Tenant — Syscora v3.0.0

## Décision retenue : une base de données par tenant

Chaque client (tenant) dispose de sa propre base de données PostgreSQL. Les données métier d'un tenant ne partagent aucune table avec un autre tenant. L'isolation est totale au niveau moteur.

**Rejetée : isolation par colonne `tenant_id`** — risque de fuite de données par oubli de filtre, complexité des contraintes UNIQUE, migrations plus difficiles à raisonner.

---

## Schéma global

```
┌──────────────────────────────────────────────────────────┐
│                   SYSCORA PLATFORM                        │
│                                                          │
│  ┌────────────────────────────────────────────────────┐  │
│  │           Base de données MASTER                   │  │
│  │         (syscora_master)                           │  │
│  │                                                    │  │
│  │  tenants          — registre des clients           │  │
│  │  tenant_config    — slug, DB URL, plan, statut     │  │
│  │  superadmins      — opérateurs plateforme          │  │
│  │  admin_operations_log — audit des ops CLI/UI       │  │
│  │  backup_log       — historique des backups         │  │
│  └──────────────────────────┬─────────────────────────┘  │
│                             │ résolution slug → DB URL    │
│          ┌──────────────────┼──────────────┐             │
│          ▼                  ▼              ▼             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │  Tenant A    │  │  Tenant B    │  │  Tenant C    │   │
│  │              │  │              │  │              │   │
│  │ DB:          │  │ DB:          │  │ DB:          │   │
│  │ syscora_a    │  │ syscora_b    │  │ syscora_c    │   │
│  │ (34 tables)  │  │ (34 tables)  │  │ (34 tables)  │   │
│  │              │  │              │  │              │   │
│  │ Fichiers:    │  │ Fichiers:    │  │ Fichiers:    │   │
│  │ tenants/a/   │  │ tenants/b/   │  │ tenants/c/   │   │
│  │   pdfs/      │  │   pdfs/      │  │   pdfs/      │   │
│  │   exports/   │  │   exports/   │  │   exports/   │   │
│  │   uploads/   │  │   uploads/   │  │   uploads/   │   │
│  │   backups/   │  │   backups/   │  │   backups/   │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
└──────────────────────────────────────────────────────────┘
```

---

## Master Database — schéma

```python
class Tenant(Base):
    __tablename__ = "tenants"
    id         = Integer PK
    slug       = String unique index  # ex: "cabinet-dupont"
    name       = String
    status     = Enum(active, suspended, trial, archived)
    plan       = Enum(PCG, SYSCOHADA)
    db_url     = String  # URL connexion DB tenant
    files_path = String  # chemin absolu répertoire fichiers
    created_at = DateTime
    expires_at = DateTime nullable  # si trial

class TenantConfig(Base):
    __tablename__ = "tenant_config"
    id        = Integer PK
    tenant_id = FK → tenants
    key       = String
    value     = Text
    # UNIQUE(tenant_id, key)

class SuperAdmin(Base):
    __tablename__ = "superadmins"
    id              = Integer PK
    email           = String unique
    hashed_password = String
    is_active       = Boolean
    created_at      = DateTime
```

---

## Flux de routing JWT → DB tenant

```
1. Client envoie requête avec cookie JWT (access_token)
2. TenantMiddleware extrait et décode le JWT
   payload = { "sub": "42", "tenant": "cabinet-dupont", "exp": ..., "type": "access" }
3. TenantMiddleware stocke tenant_slug dans request.state.tenant_slug
4. Router FastAPI appelle Depends(get_db)
5. get_db() lit request.state.tenant_slug
6. TenantRegistry.get_engine("cabinet-dupont")
   - Cache hit → retourne engine existant
   - Cache miss → lit db_url depuis master DB → crée engine → met en cache
7. Session créée sur l'engine du tenant
8. Requête métier traitée entièrement dans la DB tenant
```

---

## Structure fichiers par tenant

```
{TENANTS_FILES_ROOT}/        ← variable env TENANTS_FILES_ROOT
  cabinet-dupont/
    pdfs/                    ← factures PDF générées
    exports/                 ← exports FEC, CSV, Excel
    uploads/                 ← logos société, pièces jointes
    backups/                 ← pg_dump .sql.gz avec rotation
  groupe-alpha/
    pdfs/
    ...
```

---

## JWT étendu

```json
{
  "sub": "42",
  "tenant": "cabinet-dupont",
  "exp": 1748000000,
  "type": "access"
}
```

**Super-admin JWT (séparé) :**
```json
{
  "sub": "sa_01",
  "role": "superadmin",
  "exp": 1748000000,
  "type": "access"
}
```

---

## Fichiers backend impactés

| Fichier | Nature de l'impact |
|---|---|
| `database.py` | Refactoring complet : engine factory par tenant |
| `auth.py` | JWT payload étendu avec tenant_slug |
| `main.py` | Middleware TenantRouter + lifespan close_all_engines |
| `router_auth.py` | Login multi-tenant + switch-tenant |
| Tous les `router_*.py` (21) | Vérification compat get_db tenant-aware |
| `pdf_service.py` | Chemins fichiers via TenantFileService |
| `email_service.py` | URLs emails par tenant |
| `audit_service.py` | Ajout tenant_slug dans les détails |
| `seeders/orchestrator.py` | Paramétrisation par tenant |
| `admin_seed.py` | Seed dans la DB tenant (pas global) |

**Nouveaux fichiers :**
- `master_models.py` — ORM master DB
- `master_database.py` — engine master
- `master_migrations/` — Alembic master
- `tenant_registry.py` — cache + factory engines
- `tenant_middleware.py` — résolution tenant
- `tenant_file_service.py` — gestion fichiers
- `tenant_db_init.py` — init schéma DB tenant
- `router_superadmin.py` — CRUD tenants
- `cli_admin.py` — CLI opérateur
- `rate_limiter.py` — Redis rate limiting
- `scripts/backup_tenant.py` — backups
- `scripts/migrate_to_multitenant.py` — migration v2→v3

---

## Stratégie de migration v2 → v3

1. Déployer le code v3 (nouveaux services, master DB)
2. Exécuter `migrate_to_multitenant.py --slug default` → crée l'entrée master pour la DB existante
3. Aucune modification des données existantes (zero-downtime)
4. Valider que les sessions JWT anciennes sont rejetées (format changé)
5. Relancer les utilisateurs en session pour qu'ils se reconnectent avec le nouveau JWT

---

## Variables d'environnement nouvelles (Epic 3)

| Variable | Rôle | Défaut dev |
|---|---|---|
| `MASTER_DATABASE_URL` | URL base master | postgresql://…/syscora_master |
| `TENANTS_FILES_ROOT` | Répertoire racine fichiers tenants | ./data/tenants |
| `REDIS_URL` | URL Redis (rate limiting) | redis://localhost:6379/0 |
| `TENANT_DB_POOL_SIZE` | Pool connexions par tenant | 5 |
| `TENANT_DB_MAX_OVERFLOW` | Connexions max en pic | 10 |
| `BACKUP_SCHEDULE` | Cron expression backup | 0 2 * * * |
| `BACKUP_ENCRYPTION_KEY` | Clé chiffrement backups (optionnel) | — |
| `ALERT_EMAIL` | Email alertes ops | — |
| `METRICS_SECRET_TOKEN` | Token accès /metrics | — |
