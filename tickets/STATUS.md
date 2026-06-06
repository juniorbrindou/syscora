# Statut d'exécution — backlog actif

> **Epic 1** (001–041) : livré — tag **`v1.0.0`** · [Epic 1/](./Epic%201/)  
> **Epic 2** (042–073) : livré — tag **`v2.0.0`** · [Epic 2/](./Epic%202/)  
> **Epic 3** (074–101) : livré — tag **`v3.0.0`** · [Epic 3/](./Epic%203/)

Dernière mise à jour : 2026-06-06

---

## Backlog actif

| Élément | Détail |
|---|---|
| **Tickets ouverts** | **0** |
| **Prochain ticket** | — (Epic 4 à définir, numérotation à partir de **102**) |
| **Tickets actifs** | Racine `tickets/TICKET-NNN-*.md` (vide actuellement) |

---

## Epic 1 — MVP Syscora v1.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version** | `v1.0.0` |
| **Tickets** | 001–041 archivés dans [Epic 1/](./Epic%201/) |

---

## Epic 2 — Complétion post-MVP v2.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version cible** | `v2.0.0` |
| **Tickets** | 042–073 archivés dans [Epic 2/](./Epic%202/) |
| **Compteur** | **32 tickets livrés** · **0 ticket ouvert** |

---

## Archives Epic 2 (042–073)

| Lot | Tickets | Emplacement |
|---|---|---|
| Doc & gouvernance | 042–043 | [Epic 2/](./Epic%202/) |
| Paramètres société | 044–047 | [Epic 2/](./Epic%202/) |
| Lettrage GL | 048–050 | [Epic 2/](./Epic%202/) |
| Matrice audit | 051–056 | [Epic 2/](./Epic%202/) |
| Analytique avancée | 057–059 | [Epic 2/](./Epic%202/) |
| Admin PCG | 060–063 | [Epic 2/](./Epic%202/) |
| Qualité E2E / SYSCOHADA | 064–065 | [Epic 2/](./Epic%202/) |
| Sécurité | 066–073 | [Epic 2/](./Epic%202/) |

---

## Epic 3 — Entreprise & montée en charge v3.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version cible** | `v3.0.0` |
| **Tickets** | 074–101 dans [Epic 3/](./Epic%203/) |
| **Compteur** | **28 tickets livrés** · **0 ticket ouvert** · tag `v3.0.0` |
| **Architecture** | [Epic 3/ARCHITECTURE-MULTITENANT.md](./Epic%203/ARCHITECTURE-MULTITENANT.md) |

### Phase 1 — Fondation tenant (074–080)

| # | Titre | Effort | Statut |
|---|---|---|---|
| 074 | Architecture doc + PRD Epic 3 multi-tenant | M | ✅ livré |
| 075 | Master DB : modèle Tenant + TenantConfig + SuperAdmin | M | ✅ livré |
| 076 | TenantRegistry service : résolution slug → DB URL + cache | M | ✅ livré |
| 077 | Refactor auth : JWT payload inclut tenant_slug | M | ✅ livré |
| 078 | Middleware TenantRouter : résolution tenant sur chaque requête | L | ✅ livré |
| 079 | Repository fichiers : structure par tenant, TenantFileService | M | ✅ livré |
| 080 | CLI admin : gestion des tenants (create / list / suspend) | S | ✅ livré |

### Phase 2 — Isolation données (081–088)

| # | Titre | Effort | Statut |
|---|---|---|---|
| 081 | Refactor database.py : engine factory par tenant + pool | L | ✅ livré |
| 082 | Refactor seeders : paramétrisation par tenant | M | ✅ livré |
| 083 | Refactor routers : sessions DB tenant-aware (21 routers) | XL | ✅ livré |
| 084 | Refactor services métier : chemins fichiers et emails par tenant | M | ✅ livré |
| 085 | Migration DB : initialisation schéma per-tenant via Alembic | L | ✅ livré |
| 086 | Migration données existantes → Tenant 1 | M | ✅ livré |
| 087 | Tests isolation : vérification cross-tenant impossible | M | ✅ livré |
| 088 | Tests E2E Playwright : scénarios multi-tenant | M | ✅ livré |

### Phase 3 — Frontend multi-tenant (089–094)

| # | Titre | Effort | Statut |
|---|---|---|---|
| 089 | Frontend login : sélecteur de société | M | ✅ livré |
| 090 | Frontend : intercepteur Angular X-Tenant-ID + tenant store | S | ✅ livré |
| 091 | Frontend SuperAdmin : dashboard de gestion des tenants | L | ✅ livré |
| 092 | Frontend : wizard de création d'un nouveau tenant | L | ✅ livré |
| 093 | Frontend : paramètres société scopés par tenant | S | ✅ livré |
| 094 | Frontend : indicateur tenant courant dans le shell | S | ✅ livré |

### Phase 4 — Industrialisation prod (095–101)

| # | Titre | Effort | Statut |
|---|---|---|---|
| 095 | Rate limiting Redis | M | ✅ livré |
| 096 | Logs structurés : champ tenant_slug systématique | S | ✅ livré |
| 097 | Backup automatisé par tenant (pg_dump + rotation) | M | ✅ livré |
| 098 | Docker Compose production multi-tenant | M | ✅ livré |
| 099 | Documentation déploiement + runbook opérationnel | M | ✅ livré |
| 100 | Observabilité : métriques Prometheus par tenant | M | ✅ livré |
| 101 | Tag v3.0.0 & release GitHub | S | ✅ livré |

---

## Journal

| Date | Action |
|---|---|
| 2026-06-06 | **Doc dev synchronisée v3** — README, CLAUDE, AGENTS, tickets/, guide `Docs/migration-v2-to-v3.md` |
| 2026-06-05 | **Epic 3 clôturé** — 28/28 tickets livrés, tag `v3.0.0` posé |
| 2026-06-05 | **Epic 3 ouvert** — 28 tickets (074–101) créés, architecture multi-tenant validée |
| 2026-06-05 | **Epic 2 clôturé** — tickets 064–065 (Playwright E2E CI, validation SYSCOHADA pytest) |
| 2026-06-05 | **Lot sécurité Epic 2** — tickets 066–073 livrés |
| 2026-06-05 | **Lot Epic 2 axes 1–6** — tickets 042–063 livrés |
| 2026-06-05 | **Epic 1 clôturé** — tag `v1.0.0` |
