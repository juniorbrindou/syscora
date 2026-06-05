# TICKET-080 — CLI admin : gestion des tenants (create / list / suspend)

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 1 — Fondation tenant |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Outils opérationnels |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-076, TICKET-079 |

## Contexte

L'opérateur de la plateforme (super-admin) doit pouvoir gérer les tenants en ligne de commande sans passer par l'UI. Le CLI est utile pour l'onboarding initial, les opérations de maintenance, et les scripts de déploiement automatisé.

## Objectif

Créer `backend/cli_admin.py` : script CLI Python (via `argparse` ou `typer`) pour les opérations de gestion des tenants depuis la console serveur.

## Critères d'acceptation

- [ ] Commandes disponibles :
  - `python cli_admin.py tenant create --name "Cabinet Dupont" --plan PCG --admin-email admin@dupont.fr` → crée tenant, initialise DB, seed, répertoire fichiers
  - `python cli_admin.py tenant list` → tableau des tenants (slug, name, status, plan, created_at)
  - `python cli_admin.py tenant suspend --slug cabinet-dupont` → status → suspended
  - `python cli_admin.py tenant activate --slug cabinet-dupont` → status → active
  - `python cli_admin.py tenant info --slug cabinet-dupont` → détails complets (DB URL masquée, files_path)
  - `python cli_admin.py superadmin create --email ops@syscora.com` → crée super-admin
- [ ] Confirmation demandée pour `suspend` et toute opération destructive
- [ ] Slug auto-généré depuis `name` si non fourni (slugify : minuscules, tirets, sans accents)
- [ ] Mot de passe admin du tenant généré aléatoirement si non fourni, affiché une seule fois
- [ ] Toutes les opérations loggées dans la master DB (table `admin_operations_log`)
- [ ] Accessible depuis Docker : `docker-compose exec api python cli_admin.py tenant list`

## Definition of Done

- CLI fonctionnel en développement et en Docker
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/cli_admin.py` (nouveau)
- `backend/master_models.py` (table admin_operations_log)
