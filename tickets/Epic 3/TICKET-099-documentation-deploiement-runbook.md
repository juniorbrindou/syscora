# TICKET-099 — Documentation déploiement multi-tenant + runbook opérationnel

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 4 — Industrialisation prod |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Documentation |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-086, TICKET-097, TICKET-098 |

## Contexte

Syscora v3.0.0 est un logiciel multi-tenant déployable en production. Sans documentation opérationnelle, un administrateur système ne peut pas déployer, gérer les tenants, ni répondre à un incident. Le runbook est indispensable avant de tagguer v3.0.0.

## Objectif

Rédiger la documentation de déploiement et le runbook opérationnel pour Syscora v3.0.0 multi-tenant.

## Critères d'acceptation

- [ ] `Docs/deploiement-multitenant.md` :
  - Prérequis (Docker, PostgreSQL 15, Redis 7, espace disque)
  - Variables d'environnement obligatoires vs optionnelles (tableau complet)
  - Procédure de premier déploiement (clone → env → docker-compose up → CLI init master → créer tenant 1)
  - Procédure de mise à jour (git pull → migrations master → migrations tenants → docker-compose up --build)
  - Configuration nginx reverse proxy (SSL, headers sécurité)
- [ ] `Docs/runbook-operations.md` :
  - Créer un nouveau tenant (CLI + UI SuperAdmin)
  - Suspendre/réactiver un tenant
  - Restaurer un backup tenant (pg_restore depuis `tenants/{slug}/backups/`)
  - Résoudre un blocage de connexion DB (pool exhausted)
  - Ajouter un super-admin
  - Appliquer une migration sur tous les tenants
  - Rotation des secrets (SECRET_KEY, SMTP)
- [ ] `Docs/migration-v2-to-v3.md` (complet, voir TICKET-086)
- [ ] `README.md` mis à jour : section "Multi-tenant" avec lien vers docs
- [ ] `CLAUDE.md` mis à jour : stack et architecture section Epic 3

## Definition of Done

- Documentation complète et testée par un tiers (reproduction du déploiement depuis zéro)
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `Docs/deploiement-multitenant.md` (nouveau)
- `Docs/runbook-operations.md` (nouveau)
- `README.md` (mise à jour)
- `CLAUDE.md` (mise à jour architecture)
