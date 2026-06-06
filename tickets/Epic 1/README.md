# Epic 1 — MVP Syscora v1.0.0

Tickets **terminés** de l'**Epic 1 — MVP Syscora v1.0.0** (001–041).  
Tag git : **`v1.0.0`** — *Syscora v1.0.0 — Epic 1 (MVP comptabilité)*

Ne pas modifier sauf correction documentaire. Le backlog actif (Epic 2) est à la racine `tickets/`.

## Vue Epic 1

| Lot | Tickets | Commit / note |
|---|---|---|
| Phase 2 Backend (comptabilité) | [001](./TICKET-001-export-pdf-factures.md) … [010](./TICKET-010-reouverture-periode-comptable.md) | `5409aa1` |
| Phase 1 Core | [011](./TICKET-011-migration-email-verified.md) … [013](./TICKET-013-auth-frontend-e2e.md) | — |
| Phase 3 Frontend | [014](./TICKET-014-ui-pdf-factures.md) … [024](./TICKET-024-ux-permissions-dark-responsive.md), [037](./TICKET-037-ui-sidebar-retractable.md) … [041](./TICKET-041-ui-sidebar-contraste-texte.md) | — |
| Phase 4 Qualité | [025](./TICKET-025-pytest-conftest-stable.md) … [027](./TICKET-027-logs-structure.md), [026](./TICKET-026-ci-github-actions.md) | — |
| Phase 5 Plans comptables | [031](./TICKET-031-modele-registre-plans-comptables.md) … [036](./TICKET-036-regles-metier-plan-aware.md) | — |
| Polish / doc backend | [028](./TICKET-028-parametres-societe.md) … [030](./TICKET-030-sync-documentation-roadmap.md) | API paramètres société livrée ; UI → Epic 2 |

## Index complet (001–041)

| ID | Fichier | Traité par | Traité le |
|---|---|---|---|
| 001 | [Export PDF](./TICKET-001-export-pdf-factures.md) | Cursor Agent | 2026-06-05 |
| 002 | [Audit log](./TICKET-002-audit-log-transversal.md) | Cursor Agent | 2026-06-05 |
| 003 | [Blocage période](./TICKET-003-blocage-periode-cloturee.md) | Cursor Agent | 2026-06-05 |
| 004 | [RevisionBudget](./TICKET-004-revision-budget.md) | Cursor Agent | 2026-06-05 |
| 005 | [Import OFX/MT940](./TICKET-005-import-ofx-mt940.md) | Cursor Agent | 2026-06-05 |
| 006 | [Rapprochement auto](./TICKET-006-rapprochement-bancaire-auto.md) | Cursor Agent | 2026-06-05 |
| 007 | [Budget vs réalisé](./TICKET-007-budget-vs-realise-correction.md) | Cursor Agent | 2026-06-05 |
| 008 | [Facture ↔ GL](./TICKET-008-facture-ecriture-gl-tiers.md) | Cursor Agent | 2026-06-05 |
| 009 | [Équilibre GL](./TICKET-009-validation-equilibre-ecritures-gl.md) | Cursor Agent | 2026-06-05 |
| 010 | [Réouverture période](./TICKET-010-reouverture-periode-comptable.md) | Cursor Agent | 2026-06-05 |
| 011 | [Migration BDD](./TICKET-011-migration-email-verified.md) | Cursor Agent | 2026-06-05 |
| 012 | [Email SMTP](./TICKET-012-email-service-smtp.md) | Cursor Agent | 2026-06-05 |
| 013 | [Auth frontend E2E](./TICKET-013-auth-frontend-e2e.md) | Cursor Agent | 2026-06-05 |
| 014 | [UI PDF factures](./TICKET-014-ui-pdf-factures.md) | Cursor Agent | 2026-06-05 |
| 015 | [UI journal audit](./TICKET-015-ui-audit-log.md) | Cursor Agent | 2026-06-05 |
| 016 | [UI trésorerie](./TICKET-016-ui-tresorerie.md) | Cursor Agent | 2026-06-05 |
| 017–024 | Frontend Phase 3 (rapprochement, périodes, budgets, …) | Cursor Agent | 2026-06-05 |
| 025 | [Pytest stable](./TICKET-025-pytest-conftest-stable.md) | Cursor Agent | 2026-06-05 |
| 026–030 | CI, logs, paramètres société (API), budget analytique, docs | Cursor Agent | 2026-06-05 |
| 031–036 | Plans comptables PCG/SYSCOHADA | Cursor Agent | 2026-06-05 |
| 037 | [Sidebar rétractable](./TICKET-037-ui-sidebar-retractable.md) | Cursor Agent | 2026-06-05 |
| 038 | [Type facture segmenté](./TICKET-038-ui-facture-type-segmented.md) | Cursor Agent | 2026-06-05 |
| 039 | [Dropdown TVA lignes](./TICKET-039-ui-facture-ligne-tva-dropdown.md) | Cursor Agent | 2026-06-05 |
| 040 | [Audit export PDF facture](./TICKET-040-audit-export-pdf-facture.md) | Cursor Agent | 2026-06-05 |
| 041 | [Contraste texte sidebar](./TICKET-041-ui-sidebar-contraste-texte.md) | Cursor Agent | 2026-06-05 |

## Règle de classement (Epic 2)

Quand un ticket Epic 2 passe en statut **terminé** :

1. Mettre à jour **Assigné à / Traité par** dans le fichier ticket.
2. Déplacer `TICKET-NNN-*.md` de `tickets/` vers **`tickets/Epic 2/`**.
3. Retirer la ligne de `tickets/STATUS.md` (backlog actif).
4. Ajouter une ligne dans [Epic 2/README.md](../Epic%202/README.md).
