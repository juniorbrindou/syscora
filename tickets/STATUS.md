# Statut d'exécution — backlog actif

> **Epic 1** (001–041) : livré — tag **`v1.0.0`** · [Epic 1/](./Epic%201/)  
> **Epic 2** (042+) : backlog actif ci-dessous · Plan → [PHASES.md](./PHASES.md)

Dernière mise à jour : 2026-06-05

---

## Epic 1 — MVP Syscora v1.0.0 (livré)

| Élément | Détail |
|---|---|
| **Version** | `v1.0.0` |
| **Tag git** | `v1.0.0` — *Syscora v1.0.0 — Epic 1 (MVP comptabilité)* |
| **Tickets** | 001–041 archivés dans [Epic 1/](./Epic%201/) |
| **Périmètre** | Backend comptable, auth, frontend principal, CI pytest, plans PCG/SYSCOHADA |

---

## Prochaines priorités Epic 2

1. **Documentation** (042–043) — aligner gouvernance avant développement UI
2. **Paramètres société** (044–047) — page admin, API frontend, menu, PDF ↔ BDD
3. **Lettrage GL** (048–050) — page, api.service, actions lettrage/délettrage
4. **Matrice audit** (051–056) — FEC, imports, PCG, rapports, enum EXPORT, tests
5. **Analytique avancée** (057–059) — sections, répartitions, api.service
6. **Admin PCG** (060–063) — switch plan, CRUD comptes/TVA, arborescence
7. **Qualité** (064–065) — E2E CI frontend, validation SYSCOHADA E2E
8. **Sécurité** (066–073) — audit `security_best_practices_report.md` (P1 : 066–071)

**Prochain ticket recommandé :** [TICKET-042](./TICKET-042-doc-sync-gouvernance-epic2.md)  
*(Sécurité P1 : [TICKET-066](./TICKET-066-sec-cors-allowlist.md) en parallèle si priorité infra)*

---

## Prochain ticket

```
TICKET-042 — Sync documentation gouvernance Epic 2
```

---

## Backlog actif Epic 2 (24 tickets)

| Ordre | ID | Axe | Titre | Priorité | Statut | Effort |
|---|---|---|---|---|---|---|
| 1 | 042 | Doc | [Sync doc gouvernance Epic 2](./TICKET-042-doc-sync-gouvernance-epic2.md) | P2 | ouvert | S |
| 2 | 043 | Doc | [Priorités Epic 2](./TICKET-043-doc-priorites-epic2.md) | P2 | ouvert | S |
| 3 | 044 | Param. société | [Page admin paramètres société](./TICKET-044-ui-page-parametres-societe.md) | P1 | ouvert | M |
| 4 | 045 | Param. société | [api.service paramètres société](./TICKET-045-api-service-parametres-societe.md) | P1 | ouvert | S |
| 5 | 046 | Param. société | [Menu paramètres société](./TICKET-046-menu-parametres-societe.md) | P2 | ouvert | S |
| 6 | 047 | Param. société | [PDF lit paramètres BDD](./TICKET-047-verif-pdf-parametres-bdd.md) | P2 | ouvert | S |
| 7 | 048 | Lettrage | [Page lettrage GL](./TICKET-048-ui-page-lettrage-gl.md) | P1 | ouvert | M |
| 8 | 049 | Lettrage | [api.service lettrage](./TICKET-049-api-service-lettrage.md) | P1 | ouvert | S |
| 9 | 050 | Lettrage | [Actions lettrage / délettrage](./TICKET-050-ui-actions-lettrage-delettrage.md) | P1 | ouvert | M |
| 10 | 051 | Audit | [Vérif audit export PDF](./TICKET-051-audit-verif-export-pdf.md) | P2 | ouvert | S |
| 11 | 052 | Audit | [Audit export FEC](./TICKET-052-audit-export-fec.md) | P1 | ouvert | S |
| 12 | 053 | Audit | [Audit imports + switch PCG](./TICKET-053-audit-imports-changement-pcg.md) | P2 | ouvert | M |
| 13 | 054 | Audit | [Audit exports rapports](./TICKET-054-audit-exports-rapports.md) | P2 | ouvert | M |
| 14 | 055 | Audit | [Enum EXPORT + badge UI](./TICKET-055-audit-enum-export-badge-ui.md) | P2 | ouvert | M |
| 15 | 056 | Audit | [Tests pytest matrice audit](./TICKET-056-tests-pytest-matrice-audit.md) | P2 | ouvert | M |
| 16 | 057 | Analytique | [CRUD sections analytiques](./TICKET-057-ui-crud-sections-analytiques.md) | P2 | ouvert | M |
| 17 | 058 | Analytique | [Répartitions analytiques UI](./TICKET-058-ui-repartitions-analytiques.md) | P2 | ouvert | L |
| 18 | 059 | Analytique | [api.service analytique avancé](./TICKET-059-api-service-analytique-avance.md) | P2 | ouvert | S |
| 19 | 060 | Admin PCG | [Switch plan PCG/SYSCOHADA](./TICKET-060-ui-switch-plan-pcg-syscohada.md) | P1 | ouvert | M |
| 20 | 061 | Admin PCG | [CRUD comptes généraux](./TICKET-061-ui-crud-comptes-generaux.md) | P2 | ouvert | M |
| 21 | 062 | Admin PCG | [CRUD taux TVA](./TICKET-062-ui-crud-taux-tva.md) | P2 | ouvert | S |
| 22 | 063 | Admin PCG | [Arborescence PCG hiérarchique](./TICKET-063-ui-arborescence-pcg-hierarchique.md) | P3 | ouvert | M |
| 23 | 064 | Qualité | [E2E frontend + CI npm test](./TICKET-064-tests-e2e-ci-frontend.md) | P2 | ouvert | L |
| 24 | 065 | Qualité | [Validation SYSCOHADA E2E](./TICKET-065-validation-syscohada-e2e.md) | P2 | ouvert | L |
| 25 | 066 | Sécurité | [CORS allowlist SEC-001](./TICKET-066-sec-cors-allowlist.md) | P1 | ouvert | S |
| 26 | 067 | Sécurité | [Masquer erreurs internes SEC-002](./TICKET-067-sec-masquer-erreurs-internes.md) | P1 | ouvert | S |
| 27 | 068 | Sécurité | [CSRF auth cookies SEC-003](./TICKET-068-sec-csrf-cookies-auth.md) | P1 | ouvert | M |
| 28 | 069 | Sécurité | [JWT hors corps réponse SEC-004](./TICKET-069-sec-jwt-hors-corps-reponse.md) | P1 | ouvert | S |
| 29 | 070 | Sécurité | [Seed admin sécurisé SEC-005](./TICKET-070-sec-seed-admin-securise.md) | P1 | ouvert | S |
| 30 | 071 | Sécurité | [MDP clair email création SEC-006](./TICKET-071-sec-mdp-clair-email-creation.md) | P1 | ouvert | M |
| 31 | 072 | Sécurité | [Durcissement backend API SEC-007–014](./TICKET-072-sec-durcissement-backend-api.md) | P2 | ouvert | M |
| 32 | 073 | Sécurité | [Durcissement frontend & infra SEC-013–018](./TICKET-073-sec-durcissement-frontend-infra.md) | P2 | ouvert | M |

**Compteur Epic 2 : 32 tickets ouverts** (042–073)

---

## Archives Epic 1

| Lot | Tickets | Emplacement |
|---|---|---|
| Backend comptabilité | 001–010 | [Epic 1/](./Epic%201/) |
| Core & auth | 011–013 | [Epic 1/](./Epic%201/) |
| Frontend Phase 3 | 014–024, 037–041 | [Epic 1/](./Epic%201/) |
| Qualité & ops | 025–027, 026 | [Epic 1/](./Epic%201/) |
| Plans comptables | 031–036 | [Epic 1/](./Epic%201/) |
| Polish / doc | 028–030 | [Epic 1/](./Epic%201/) |

---

## Journal

| Date | Action |
|---|---|
| 2026-06-05 | **Epic 1 clôturé** — tag `v1.0.0`, dossier `Epic 1/` |
| 2026-06-05 | **8 tickets sécurité** — 066–073 (audit `security_best_practices_report.md`) |
| 2026-06-05 | **Epic 2 ouvert** — 24 tickets 042–065 (6 axes + bonus qualité) |
| 2026-06-05 | TICKET-038–041 terminés — type facture, TVA, audit PDF, sidebar |
| 2026-06-05 | Lot 017–037 terminé — frontend, CI, plans comptables |
