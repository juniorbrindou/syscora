# TICKET-074 — Architecture & PRD Epic 3 — Multi-Tenant

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 1 — Fondation tenant |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Documentation / Architecture |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | Epic 2 livré (073) |

## Contexte

Epic 2 est clôturé (v2.0.0). Syscora est aujourd'hui mono-tenant : une seule société, une seule base de données, aucune isolation entre clients. L'objectif d'Epic 3 est de faire de Syscora un logiciel multi-tenant déployable en entreprise, où chaque client (cabinet, groupe, filiale) dispose de sa propre base de données PostgreSQL isolée et d'un répertoire de fichiers dédié.

## Objectif

Rédiger le document d'architecture technique Epic 3 et mettre à jour le PRD pour formaliser :

- Le modèle multi-tenant retenu (une DB par tenant)
- La structure de la base master (registre des tenants)
- La stratégie de routing des connexions DB
- Le modèle de fichiers par tenant
- Les décisions d'architecture impactant le code existant

## Critères d'acceptation

- [ ] `tickets/Epic 3/ARCHITECTURE-MULTITENANT.md` rédigé avec schémas ASCII
- [ ] Décision documentée : une DB par tenant (vs row-level security)
- [ ] Schéma master DB (tables `tenants`, `tenant_config`, `superadmins`)
- [ ] Schéma structure fichiers `/var/syscora/tenants/{slug}/`
- [ ] Flux de routing JWT → tenant_slug → DB URL documenté
- [ ] Liste des fichiers backend impactés (database.py, auth.py, models.py, 21 routers, seeders)
- [ ] Stratégie de migration des données existantes (tenant 1 = société actuelle)
- [ ] PRD mis à jour avec section Epic 3

## Definition of Done

- Document architecture validé avec le product owner
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `tickets/Epic 3/ARCHITECTURE-MULTITENANT.md` (nouveau)
- `PRD.md` (section Epic 3 ajoutée)
- `CLAUDE.md` (mise à jour roadmap)
