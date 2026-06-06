# Migration Syscora v2.0.0 → v3.0.0 (multi-tenant)

Guide de passage d'une installation **mono-tenant** (v2) vers l'architecture **multi-tenant** (v3).

> Runbook opérationnel complet : [RUNBOOK-MULTITENANT.md](./RUNBOOK-MULTITENANT.md)  
> Architecture : [tickets/Epic 3/ARCHITECTURE-MULTITENANT.md](../tickets/Epic%203/ARCHITECTURE-MULTITENANT.md)

---

## Résumé des changements

| Domaine | v2 (mono-tenant) | v3 (multi-tenant) |
|---|---|---|
| Base de données | Une seule DB (`syscora`) | Master DB (`syscora_master`) + **une DB par tenant** |
| Fichiers | Répertoire unique | `{TENANTS_FILES_ROOT}/{slug}/` (pdfs, exports, uploads, backups) |
| JWT | `{ sub, type, … }` | Inclut **`tenant`** (slug) dans access et refresh tokens |
| Login | Email + mot de passe | Email → liste des sociétés → login avec **`tenant_slug`** |
| En-tête API | — | **`X-Tenant-ID`** (slug) sur les requêtes métier |
| Admin plateforme | — | SuperAdmin + CLI `cli_admin.py` + UI `/superadmin` |
| Variables env | `DATABASE_URL` | `MASTER_DATABASE_URL` + `DATABASE_URL` (legacy / tenant par défaut) |

---

## Prérequis

- Sauvegarde complète de la base v2 (`pg_dump`) et des fichiers uploadés/PDF
- PostgreSQL 15+
- Syscora v3.0.0 déployé (code + dépendances)
- Fenêtre de maintenance (API arrêtée pendant la migration)

---

## Étape 1 — Sauvegarder l'existant

```bash
pg_dump -Fc -f syscora_v2_backup.pgdump "$DATABASE_URL"
# Copier aussi les répertoires de fichiers existants si hors DB
```

---

## Étape 2 — Configurer les variables v3

Dans `backend/.env` (ou `.env` racine pour Docker) :

```env
ENV=production
SECRET_KEY=<clé-forte>

# DB tenant existante (v2) — reste la source des données métier
DATABASE_URL=postgresql://user:pass@host:5432/syscora

# Registre multi-tenant (nouvelle base)
MASTER_DATABASE_URL=postgresql://user:pass@host:5432/syscora_master

TENANTS_FILES_ROOT=/data/tenants
TENANT_DB_POOL_SIZE=5
TENANT_DB_MAX_OVERFLOW=10

SUPERADMIN_EMAIL=superadmin@votre-domaine.com
SUPERADMIN_INITIAL_PASSWORD=<mot-de-passe-fort>
```

Créer la base master si elle n'existe pas :

```bash
createdb syscora_master
```

---

## Étape 3 — Dry-run de la migration

```bash
cd backend
python scripts/migrate_to_multitenant.py --slug default --dry-run
```

Vérifie sans modifier :
- Initialisation master DB
- Enregistrement du tenant `default` pointant vers `DATABASE_URL`
- Création du répertoire `{TENANTS_FILES_ROOT}/default/`
- Mapping `admin@syscora.com` → tenant `default`

Adapter `--slug` au nom de société souhaité (ex. `cabinet-dupont`).

---

## Étape 4 — Appliquer la migration

```bash
cd backend
python scripts/migrate_to_multitenant.py --slug default
```

Le script :
1. Initialise `syscora_master` (tables `tenants`, `tenant_config`, `superadmins`, `user_tenant_map`, …)
2. Enregistre le tenant avec l'URL DB v2 existante
3. Crée l'arborescence fichiers du tenant
4. Associe les utilisateurs connus au tenant dans `user_tenant_map`

---

## Étape 5 — Vérifications post-migration

```bash
# Lister les tenants
python cli_admin.py tenant-list

# Détail du tenant migré
python cli_admin.py tenant-info --slug default

# Health check API
curl http://localhost:8000/health
```

**Login UI :**
1. Saisir l'email utilisateur → la liste des sociétés doit afficher le tenant migré
2. Sélectionner la société et se connecter
3. Vérifier qu'une écriture / facture existante est toujours accessible

**Isolation (si plusieurs tenants) :**
- Créer un 2ᵉ tenant test via CLI ou SuperAdmin UI
- Confirmer qu'aucune donnée du tenant A n'apparaît dans le tenant B

---

## Breaking changes applicatifs

### Frontend

- Le flux login peut exiger **deux appels** : liste des tenants puis login avec `tenant_slug`
- Le store `TenantStoreService` persiste le tenant courant en session
- L'intercepteur envoie `X-Tenant-ID` sur chaque requête API

### API / intégrations

- Les tokens JWT v2 **sans claim `tenant`** ne sont plus valides → reconnexion obligatoire
- Les scripts ou clients HTTP doivent envoyer `X-Tenant-ID: <slug>` (ou utiliser le cookie de session post-login)
- `DATABASE_URL` seul ne suffit plus pour le routing : la résolution passe par la master DB

### Déploiement

- Ajouter `MASTER_DATABASE_URL` et `TENANTS_FILES_ROOT` au secret manager
- Monter un volume persistant pour `{TENANTS_FILES_ROOT}`
- Configurer Redis si rate limiting distribué activé (voir `.env.example`)

---

## Rollback

En cas d'échec avant bascule DNS :

1. Arrêter l'API v3
2. Restaurer la sauvegarde v2 : `pg_restore -d syscora syscora_v2_backup.pgdump`
3. Redéployer l'image / binaire v2.0.0

La master DB `syscora_master` peut être supprimée sans impact sur la DB v2 d'origine.

---

## Nouvelle installation v3 (sans migration)

Pour un déploiement neuf (pas de v2) :

```bash
createdb syscora_master
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000

python cli_admin.py tenant-create \
  --name "Cabinet Demo" \
  --slug cabinet-demo \
  --plan PCG \
  --admin-email admin@cabinet-demo.com \
  --demo-data
```

Voir [RUNBOOK-MULTITENANT.md](./RUNBOOK-MULTITENANT.md) pour backup, monitoring et incidents.
