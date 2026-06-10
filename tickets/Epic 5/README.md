# Epic 5 — Reporting analytique avancé & Clôture d'exercice

**Version :** `v5.0.0` · **Statut :** ✅ livré (22/22 tickets)  
Architecture → [ARCHITECTURE-REPORTING-CLOTURE.md](./ARCHITECTURE-REPORTING-CLOTURE.md)  
Plan → [STATUS.md](../STATUS.md)

## Périmètre

| Axe | Description |
|---|---|
| **Clôture d'exercice** | ExerciceComptable, écritures résultat automatiques, report à nouveau, verrouillage |
| **Rapports analytiques** | P&L par axe/section, balance segmentée, comparaison budget/réel multi-périodes |
| **Exports** | Excel/CSV sur tous les rapports et données brutes (openpyxl) |
| **Avoirs** | Crédit notes liés aux factures, PDF, émission |
| **Relances clients** | Envoi email via SMTP existant, niveaux, historique par tiers |

## Index tickets

| # | Titre | Phase | Effort | Statut |
|---|---|---|---|---|
| 117 | Architecture doc + PRD Epic 5 | Architecture | M | ✅ terminé |
| 118 | Roadmap & priorités Epic 5 | Architecture | S | ✅ terminé |
| 119 | Modèle DB ExerciceComptable + entités clôture | Backend clôture | M | ✅ terminé |
| 120 | Service clôture automatique (résultat + report à nouveau) | Backend clôture | L | ✅ terminé |
| 121 | API REST clôture d'exercice | Backend clôture | M | ✅ terminé |
| 122 | API rapport P&L analytique par axe/section | Backend rapports | M | ✅ terminé |
| 123 | API balance analytique segmentée | Backend rapports | M | ✅ terminé |
| 124 | API comparaison budget vs réel multi-périodes | Backend rapports | M | ✅ terminé |
| 125 | Service + API export Excel/CSV (openpyxl) | Backend exports | M | ✅ terminé |
| 126 | Modèle + API avoirs (crédit notes) | Backend avoirs | M | ✅ terminé |
| 127 | Service + API relances clients email | Backend relances | M | ✅ terminé |
| 128 | api.service Angular : clôture + interfaces TS | Frontend clôture | S | ✅ terminé |
| 129 | UI wizard clôture d'exercice | Frontend clôture | L | ✅ terminé |
| 130 | api.service Angular : rapports analytiques + interfaces TS | Frontend rapports | S | ✅ terminé |
| 131 | UI page P&L analytique + balance segmentée | Frontend rapports | L | ✅ terminé |
| 132 | UI comparaison budget vs réel multi-périodes | Frontend rapports | M | ✅ terminé |
| 133 | UI exports Excel/CSV sur rapports et données | Frontend exports | M | ✅ terminé |
| 134 | UI avoirs : création depuis facture + liste | Frontend avoirs | L | ✅ terminé |
| 135 | UI relances clients : envoi + historique | Frontend relances | M | ✅ terminé |
| 136 | Tests pytest : clôture, rapports, exports, avoirs | Qualité | M | ✅ terminé |
| 137 | Tests E2E Playwright | Qualité | M | ✅ terminé |
| 138 | Tag v5.0.0 & release GitHub | Release | S | ✅ terminé |

**Total : 22 tickets (117–138)**
