# Statut d'exécution — backlog actif

> **Epic 1** (001–041) : livré — tag **`v1.0.0`** · [Epic 1/](./Epic%201/)  
> **Epic 2** (042–073) : livré — tag **`v2.0.0`** · [Epic 2/](./Epic%202/)  
> **Epic 3** (074–101) : livré — tag **`v3.0.0`** · [Epic 3/](./Epic%203/)  
> **Epic 4** (102–115) : livré — tag **`v4.0.0`** · [Epic 4/](./Epic%204/)  
> **Epic Fix 1** (116+) : en cours · [Epic Fix 1/](./Epic%20Fix%201/)  
> **Epic 5** (117–138) : backlog · [Epic 5/](./Epic%205/)

Dernière mise à jour : 2026-06-09

---

## Prochain ticket

| # | Ticket | Statut |
|---|---|---|
| **116** | [Filtres type factures en badges](./TICKET-116-factures-filtres-type-badges.md) | en cours |
| **117** | [Architecture doc + PRD Epic 5](./TICKET-117-architecture-doc-prd-epic5.md) | ouvert |

---

## Epic 5 — Reporting analytique avancé & Clôture d'exercice (backlog)

| Élément | Détail |
|---|---|
| **Version cible** | `v5.0.0` |
| **Tickets** | 117–138 · racine `tickets/` puis archivage `Epic 5/` |
| **Compteur** | **0 livré** · **22 à traiter** |
| **Index** | [Epic 5/README.md](./Epic%205/README.md) |
| **Architecture** | [Epic 5/ARCHITECTURE-REPORTING-CLOTURE.md](./Epic%205/ARCHITECTURE-REPORTING-CLOTURE.md) |

### Phase 1 — Architecture (117–118)

| # | Titre | Effort | Statut |
|---|---|---|---|
| 117 | Architecture doc + PRD Epic 5 | M | ouvert |
| 118 | Roadmap & priorités Epic 5 | S | ouvert |

### Phase 2 — Backend clôture d'exercice (119–121)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 119 | Modèle DB ExerciceComptable + entités clôture | M | ouvert | 117 |
| 120 | Service clôture automatique (résultat + report à nouveau) | L | ouvert | 119 |
| 121 | API REST clôture d'exercice | M | ouvert | 120 |

### Phase 3 — Backend rapports analytiques (122–124)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 122 | API rapport P&L analytique par axe/section | M | ouvert | 119 |
| 123 | API balance analytique segmentée | M | ouvert | 122 |
| 124 | API comparaison budget vs réel multi-périodes | M | ouvert | 122 |

### Phase 4 — Backend exports (125)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 125 | Service + API export Excel/CSV (openpyxl) | M | ouvert | 122, 123, 124 |

### Phase 5 — Backend avoirs & relances (126–127)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 126 | Modèle + API avoirs (crédit notes) | M | ouvert | 119 |
| 127 | Service + API relances clients email | M | ouvert | 119 |

### Phase 6 — Frontend clôture (128–129)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 128 | api.service Angular : clôture + interfaces TS | S | ouvert | 121 |
| 129 | UI wizard clôture d'exercice | L | ouvert | 128 |

### Phase 7 — Frontend rapports (130–132)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 130 | api.service Angular : rapports analytiques + interfaces TS | S | ouvert | 122, 123, 124, 125 |
| 131 | UI page P&L analytique + balance segmentée | L | ouvert | 130 |
| 132 | UI comparaison budget vs réel multi-périodes | M | ouvert | 130, 131 |

### Phase 8 — Frontend exports (133)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 133 | UI exports Excel/CSV sur rapports et données | M | ouvert | 125, 130 |

### Phase 9 — Frontend avoirs & relances (134–135)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 134 | UI avoirs : création depuis facture + liste | L | ouvert | 126, 130 |
| 135 | UI relances clients : envoi + historique | M | ouvert | 127, 134 |

### Phase 10 — Qualité & release (136–138)

| # | Titre | Effort | Statut | Dépendances |
|---|---|---|---|---|
| 136 | Tests pytest : clôture, rapports, exports, avoirs | M | ouvert | 121–127 |
| 137 | Tests E2E Playwright | M | ouvert | 129, 131, 132, 133, 134, 135, 136 |
| 138 | Tag v5.0.0 & release GitHub | S | ouvert | 136, 137 |

---

## Epic Fix 1 — Correctifs post-v4.0.0 (actif)

| Élément | Détail |
|---|---|
| **Version cible** | `v4.0.x` (patch) |
| **Tickets** | 116+ · racine `tickets/` puis archivage `Epic Fix 1/` |
| **Compteur** | **0 livré** · **1 en cours** |
| **Index** | [Epic Fix 1/README.md](./Epic%20Fix%201/README.md) |
| **Modèle** | [Epic Fix 1/TEMPLATE-FIX.md](./Epic%20Fix%201/TEMPLATE-FIX.md) |

| # | Titre | Priorité | Statut |
|---|---|---|---|
| 116 | Filtres type factures en badges | P3 | en cours |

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
