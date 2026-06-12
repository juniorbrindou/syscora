# Statut d'exécution — backlog actif

> **Epic 1** (001–041) : livré — tag **`v1.0.0`** · [Epic 1/](./Epic%201/)  
> **Epic 2** (042–073) : livré — tag **`v2.0.0`** · [Epic 2/](./Epic%202/)  
> **Epic 3** (074–101) : livré — tag **`v3.0.0`** · [Epic 3/](./Epic%203/)  
> **Epic 4** (102–115) : livré — tag **`v4.0.0`** · [Epic 4/](./Epic%204/)  
> **Epic Fix 1** (116+) : à jour — 116 livré · [Epic Fix 1/](./Epic%20Fix%201/)  
> **Epic 5** (117–138) : livré — tag **`v5.0.0`** · [Epic 5/](./Epic%205/)  
> **Epic 6** (139–155) : livré — tag **`v6.0.0`** · [Epic 6/](./Epic%206/)  
> **Epic 7** (156–173) : livré — tag **`v7.0.0`** · [Epic 7/](./Epic%207/)

Dernière mise à jour : 2026-06-12

---

## Prochain ticket

> **Epic 7 livrée** — 18/18 tickets terminés · tag `v7.0.0` · 2026-06-12

---

## Epic 7 — Cycle de vente & facturation électronique (✅ livré)

| Élément | Détail |
|---|---|
| **Version** | `v7.0.0` |
| **Tickets** | 156–173 · dossier `Epic 7/` |
| **Compteur** | **18/18 livrés** |
| **Index** | [Epic 7/README.md](./Epic%207/README.md) |
| **Architecture** | [Epic 7/ARCHITECTURE-CYCLE-VENTE-EINVOICING.md](./Epic%207/ARCHITECTURE-CYCLE-VENTE-EINVOICING.md) |
| **Guide utilisateur** | [Docs/GUIDE-CYCLE-VENTE.md](../Docs/GUIDE-CYCLE-VENTE.md) |
| **Changelog** | [Docs/CHANGELOG-v7.md](../Docs/CHANGELOG-v7.md) |

| # | Titre | Priorité | Phase | Statut |
|---|---|---|---|---|
| 156 | Architecture doc + PRD Epic 7 | P2 | Architecture | ✅ livré |
| 157 | Roadmap & priorités Epic 7 | P2 | Architecture | ✅ livré |
| 158 | Catalogue articles — modèle DB + API CRUD | **P1** | Backend articles | ✅ livré |
| 159 | Devis — modèle DB + API CRUD + workflow statuts | **P1** | Backend devis | ✅ livré |
| 160 | Devis — PDF + conversion devis → facture | **P1** | Backend devis | ✅ livré |
| 161 | Factures récurrentes — modèle DB + API CRUD | P2 | Backend récurrentes | ✅ livré |
| 162 | Scheduler — génération automatique récurrentes | P2 | Backend récurrentes | ✅ livré |
| 163 | Pièces jointes — modèle, stockage + API sécurisée | **P1** | Backend PJ | ✅ livré |
| 164 | Factur-X — PDF/A-3 + XML EN 16931 | **P1** | Backend e-invoicing | ✅ livré |
| 165 | api.service Angular + interfaces TS Epic 7 | P2 | Frontend | ✅ livré |
| 166 | UI catalogue articles + picker facture | P2 | Frontend | ✅ livré |
| 167 | UI devis — liste, formulaire, workflow, conversion | **P1** | Frontend | ✅ livré |
| 168 | UI factures récurrentes | P2 | Frontend | ✅ livré |
| 169 | UI pièces jointes — composant partagé | P2 | Frontend | ✅ livré |
| 170 | UI Factur-X + champs légaux tiers + menu | P2 | Frontend | ✅ livré |
| 171 | Tests pytest Epic 7 (59 tests, 5 fichiers) | P2 | Qualité | ✅ livré |
| 172 | Tests E2E Playwright Epic 7 (3 specs) | P2 | Qualité | ✅ livré |
| 173 | Tag v7.0.0 & documentation finale | P3 | Release | ✅ livré |

---

## Epic 6 — Sécurité, Qualité & Infrastructure (✅ livré)

| Élément | Détail |
|---|---|
| **Version cible** | `v6.0.0` |
| **Tickets** | 139–155 · archivage `Epic 6/` |
| **Compteur** | **17/17 livrés** |
| **Index** | [Epic 6/README.md](./Epic%206/README.md) |

| # | Titre | Priorité | Phase | Statut |
|---|---|---|---|---|
| 139 | Architecture doc + PRD Epic 6 | P2 | Architecture | ✅ livré |
| 140 | Roadmap & priorités Epic 6 | P2 | Architecture | ✅ livré |
| 141 | Validation SECRET\_KEY + blocage prod + rotation credentials | **P1** | Sécurité critique | ✅ livré |
| 142 | Suppression sessionStorage tenant — signals mémoire | **P1** | Sécurité critique | ✅ livré |
| 143 | Fix boucle infinie refresh token intercepteur | **P1** | Sécurité critique | ✅ livré |
| 144 | PermissionChecker granulaire routes factures/avoirs/relances | **P1** | Sécurité critique | ✅ livré |
| 145 | Atomicité transactions DB (logo, facture, permissions) | P2 | Backend qualité | ✅ livré |
| 146 | Scrubbing données sensibles dans les logs | P2 | Backend qualité | ✅ livré |
| 147 | Borner les queries sans limit sur tables croissantes | P2 | Backend qualité | ✅ livré |
| 148 | Cleanup subscriptions — takeUntilDestroyed | P2 | Frontend qualité | ✅ livré |
| 149 | forkJoin + validation reactive forms | P2 | Frontend qualité | ✅ livré |
| 150 | Refactor factures.ts — composants modulaires | P3 | Frontend qualité | ✅ livré |
| 151 | Docker healthchecks + resource limits + workers | **P1** | Infrastructure | ✅ livré |
| 152 | Nginx rate limiting + timeouts + security headers | P2 | Infrastructure | ✅ livré |
| 153 | Backup PostgreSQL automatisé + monitoring | P2 | Infrastructure | ✅ livré |
| 154 | Tests sécurité pytest + E2E permissions | P2 | Qualité | ✅ livré |
| 155 | Tag v6.0.0 & documentation finale | P3 | Release | ✅ livré |

---

## Epic 5 — Reporting analytique avancé & Clôture d'exercice (livré)

| Élément | Détail |
|---|---|
| **Version cible** | `v5.0.0` |
| **Tickets** | 117–138 · racine `tickets/` puis archivage `Epic 5/` |
| **Compteur** | **22/22 livrés** |
| **Index** | [Epic 5/README.md](./Epic%205/README.md) |
| **Architecture** | [Epic 5/ARCHITECTURE-REPORTING-CLOTURE.md](./Epic%205/ARCHITECTURE-REPORTING-CLOTURE.md) |

### Phase 1 — Architecture (117–118)

| # | Titre | Effort | Statut |
|---|---|---|---|
| 117 | Architecture doc + PRD Epic 5 | M | ✅ livré |
| 118 | Roadmap & priorités Epic 5 | S | ✅ livré |

### Phase 2 — Backend clôture d'exercice (119–121)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 119 | Modèle DB ExerciceComptable + entités clôture | M | ✅ livré | 117 |
| 120 | Service clôture automatique (résultat + report à nouveau) | L | ✅ livré | 119 |
| 121 | API REST clôture d'exercice | M | ✅ livré | 120 |

### Phase 3 — Backend rapports analytiques (122–124)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 122 | API rapport P&L analytique par axe/section | M | ✅ livré | 119 |
| 123 | API balance analytique segmentée | M | ✅ livré | 122 |
| 124 | API comparaison budget vs réel multi-périodes | M | ✅ livré | 122 |

### Phase 4 — Backend exports (125)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 125 | Service + API export Excel/CSV (openpyxl) | M | ✅ livré | 122, 123, 124 |

### Phase 5 — Backend avoirs & relances (126–127)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 126 | Modèle + API avoirs (crédit notes) | M | ✅ livré | 119 |
| 127 | Service + API relances clients email | M | ✅ livré | 119 |

### Phase 6 — Frontend clôture (128–129)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 128 | api.service Angular : clôture + interfaces TS | S | ✅ livré | 121 |
| 129 | UI wizard clôture d'exercice | L | ✅ livré | 128 |

### Phase 7 — Frontend rapports (130–132)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 130 | api.service Angular : rapports analytiques + interfaces TS | S | ✅ livré | 122, 123, 124, 125 |
| 131 | UI page P&L analytique + balance segmentée | L | ✅ livré | 130 |
| 132 | UI comparaison budget vs réel multi-périodes | M | ✅ livré | 130, 131 |

### Phase 8 — Frontend exports (133)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 133 | UI exports Excel/CSV sur rapports et données | M | ✅ livré | 125, 130 |

### Phase 9 — Frontend avoirs & relances (134–135)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 134 | UI avoirs : création depuis facture + liste | L | ✅ livré | 126, 130 |
| 135 | UI relances clients : envoi + historique | M | ✅ livré | 127, 134 |

### Phase 10 — Qualité & release (136–138)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 136 | Tests pytest : clôture, rapports, exports, avoirs | M | ✅ livré | 121–127 |
| 137 | Tests E2E Playwright | M | ✅ livré | 129, 131, 132, 133, 134, 135, 136 |
| 138 | Tag v5.0.0 & release GitHub | S | ✅ livré | 136, 137 |

---

## Epic Fix 1 — Correctifs post-v4.0.0 (actif)

| Élément | Détail |
|---|---|
| **Version cible** | `v4.0.x` (patch) |
| **Tickets** | 116+ · racine `tickets/` puis archivage `Epic Fix 1/` |
| **Compteur** | **1 livré** · **0 en cours** |
| **Index** | [Epic Fix 1/README.md](./Epic%20Fix%201/README.md) |
| **Modèle** | [Epic Fix 1/TEMPLATE-FIX.md](./Epic%20Fix%201/TEMPLATE-FIX.md) |

| # | Titre | Priorité | Statut |
|---|---|---|---|
| 116 | Filtres type factures en badges | P3 | ✅ terminé (2026-06-10) |

---

## Epic 4 — Répartition analytique automatique v4.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version** | `v4.0.0` |
| **Tickets** | 102–115 archivés dans [Epic 4/](./Epic%204/) |
| **Compteur** | **14/14 livrés** |
| **Architecture** | [Epic 4/ARCHITECTURE-REPARTITION-AUTO.md](./Epic%204/ARCHITECTURE-REPARTITION-AUTO.md) |
| **Guide utilisateur** | [Docs/GUIDE-REPARTITION-AUTO.md](../Docs/GUIDE-REPARTITION-AUTO.md) |

### Phase 1 — Architecture (102–103)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 102 | Architecture doc + PRD Epic 4 répartition auto | M | ✅ livré |
| 103 | Roadmap & priorités Epic 4 | S | ✅ livré |

### Phase 2 — Backend (104–108)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 104 | Modèle DB règles de répartition | M | ✅ livré | 102 |
| 105 | API CRUD règles | M | ✅ livré | 104 |
| 106 | Moteur répartition auto (service) | L | ✅ livré | 104, 105 |
| 107 | API simulation & exécution | M | ✅ livré | 106 |
| 108 | Seed démo & données test | S | ✅ livré | 105 |

### Phase 3 — Frontend (109–112)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 109 | api.service règles & exécutions | S | ✅ livré | 107 |
| 110 | UI CRUD règles | L | ✅ livré | 109 |
| 111 | UI simulation preview | M | ✅ livré | 110, 107 |
| 112 | UI exécution batch & historique | M | ✅ livré | 111 |

### Phase 4 — Qualité & release (113–115)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 113 | Tests pytest moteur & API | M | ✅ livré | 107, 108 |
| 114 | Tests E2E Playwright | M | ✅ livré | 112, 108 |
| 115 | Tag v4.0.0 & release GitHub | S | ✅ livré | 113, 114 |

---

## Epic 3 — Entreprise & montée en charge v3.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version** | `v3.0.0` |
| **Tickets** | 074–101 archivés dans [Epic 3/](./Epic%203/) |
| **Compteur** | **28/28 livrés** |

---

## Epic 2 — Complétion post-MVP v2.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version** | `v2.0.0` |
| **Tickets** | 042–073 archivés dans [Epic 2/](./Epic%202/) |
| **Compteur** | **32/32 livrés** |

---

## Epic 1 — MVP comptabilité v1.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version** | `v1.0.0` |
| **Tickets** | 001–041 archivés dans [Epic 1/](./Epic%201/) |
| **Compteur** | **41/41 livrés** |
