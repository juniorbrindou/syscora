# Statut d'exécution — backlog actif

> **Epic 1** (001–041) : livré — tag **`v1.0.0`** · [Epic 1/](./Epic%201/)  
> **Epic 2** (042–073) : livré — tag **`v2.0.0`** · [Epic 2/](./Epic%202/)  
> **Epic 3** (074–101) : livré — tag **`v3.0.0`** · [Epic 3/](./Epic%203/)  
> **Epic 4** (102–115) : livré — tag **`v4.0.0`** · [Epic 4/](./Epic%204/)  
> **Epic Fix 1** (116+) : en cours · [Epic Fix 1/](./Epic%20Fix%201/)

Dernière mise à jour : 2026-06-06

---

## Prochain ticket

| # | Ticket | Statut |
|---|---|---|
| **116** | [Filtres type factures en badges](./TICKET-116-factures-filtres-type-badges.md) | en cours |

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
