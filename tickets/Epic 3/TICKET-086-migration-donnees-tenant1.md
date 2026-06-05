# TICKET-086 — Migration données existantes → Tenant 1 (société actuelle)

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 2 — Isolation données |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Migration données |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-085 |

## Contexte

La base de données actuelle (syscora) contient des données de la société unique. Lors du passage au multi-tenant, ces données doivent devenir le "Tenant 1" (première entrée dans la master DB). Le script de migration doit être non-destructif : les données originales restent intactes, on crée juste l'entrée master et on renomme/référence la DB existante.

## Objectif

Créer un script de migration `backend/scripts/migrate_to_multitenant.py` qui transforme la base mono-tenant existante en premier tenant de la plateforme multi-tenant.

## Critères d'acceptation

- [ ] Script `migrate_to_multitenant.py` :
  - Lit la configuration actuelle (`DATABASE_URL` env)
  - Crée la master DB si elle n'existe pas
  - Crée l'entrée `Tenant` dans la master DB : `slug="default"`, `name="Société par défaut"`, `db_url=DATABASE_URL`, `files_path=TENANTS_ROOT/default`, `status=active`
  - Copie les fichiers existants (PDFs, exports) vers `TENANTS_ROOT/default/` si existants
  - Ne modifie pas les données de la DB existante (zero-downtime compatible)
- [ ] Mode `--dry-run` : affiche ce qui serait fait sans effectuer les opérations
- [ ] Mode `--slug custom-name` : permet de nommer le tenant autrement que "default"
- [ ] Rollback documenté : si quelque chose échoue, l'état original est préservé
- [ ] Documentation dans `Docs/migration-v2-to-v3.md` : procédure complète pour un admin système
- [ ] Tests : exécution du script sur une DB de test → master DB créée avec le bon tenant

## Definition of Done

- Script testé sur la DB de développement
- Documentation de migration rédigée
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/scripts/migrate_to_multitenant.py` (nouveau)
- `Docs/migration-v2-to-v3.md` (nouveau)
