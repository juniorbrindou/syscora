# Epic 6 — Sécurité, Qualité & Infrastructure

**Version :** `v6.0.0` · **Statut :** ✅ Livré (17/17 tickets) — tag `v6.0.0` · 2026-06-12  
Plan → [STATUS.md](../STATUS.md) · Phases → [PHASES.md](../PHASES.md)

## Contexte

Suite à l'audit complet du projet (2026-06-11), 21 problèmes ont été identifiés couvrant la sécurité
applicative, la qualité du code frontend/backend et la solidité de l'infrastructure Docker/Nginx.
Cette Epic traite l'intégralité de ces points avant toute nouvelle feature.

## Périmètre

| Axe | Description |
|---|---|
| **Sécurité critique** | Validation SECRET_KEY, suppression credentials exposés, fix boucle refresh token, permissions granulaires routes |
| **Backend qualité** | Transactions atomiques, logs sans données sensibles, queries bornées |
| **Frontend qualité** | Cleanup subscriptions (memory leaks), forkJoin, validation forms, refactor composants |
| **Infrastructure** | Docker healthchecks + resource limits + workers, Nginx rate limiting, backup PostgreSQL |
| **Qualité & release** | Tests sécurité pytest + E2E, tag v6.0.0 |

## Index tickets

| # | Titre | Phase | Effort | Statut |
|---|---|---|---|---|
| 139 | Architecture doc + PRD Epic 6 | Architecture | S | ✅ terminé |
| 140 | Roadmap & priorités Epic 6 | Architecture | S | 🔲 ouvert |
| 141 | Validation SECRET\_KEY + blocage prod + rotation credentials | Sécurité critique | S | 🔲 ouvert |
| 142 | Suppression sessionStorage tenant — migration vers signals mémoire | Sécurité critique | S | 🔲 ouvert |
| 143 | Fix boucle infinie refresh token dans l'intercepteur Angular | Sécurité critique | S | 🔲 ouvert |
| 144 | PermissionChecker granulaire sur routes factures / avoirs / relances | Sécurité critique | M | 🔲 ouvert |
| 145 | Atomicité transactions DB — logo upload, create\_facture, set\_permissions | Backend qualité | M | 🔲 ouvert |
| 146 | Scrubbing données sensibles dans les logs | Backend qualité | S | 🔲 ouvert |
| 147 | Borner les queries sans limit sur les tables croissantes | Backend qualité | S | 🔲 ouvert |
| 148 | Cleanup subscriptions Angular — takeUntilDestroyed sur composants clés | Frontend qualité | M | 🔲 ouvert |
| 149 | forkJoin + validation reactive forms (écritures & factures) | Frontend qualité | M | 🔲 ouvert |
| 150 | Refactor factures.ts — extraction modales en composants standalone | Frontend qualité | L | 🔲 ouvert |
| 151 | Docker — healthchecks + resource limits + uvicorn multi-workers | Infrastructure | M | 🔲 ouvert |
| 152 | Nginx — rate limiting + timeouts proxy | Infrastructure | S | 🔲 ouvert |
| 153 | Backup PostgreSQL automatisé + monitoring disk | Infrastructure | M | 🔲 ouvert |
| 154 | Tests sécurité pytest + E2E permissions | Qualité | M | 🔲 ouvert |
| 155 | Tag v6.0.0 & documentation finale | Release | S | 🔲 ouvert |

**Total : 17 tickets (139–155)**
