# DAM — Done Archive Module

Tickets **terminés** (traités et commités). Ne pas modifier sauf correction documentaire.

| Phase | Tickets | Commit |
|---|---|---|
| Phase 1 Core | [011](./TICKET-011-migration-email-verified.md) … [013](./TICKET-013-auth-frontend-e2e.md) | — |
| Phase 3 (début) | [014](./TICKET-014-ui-pdf-factures.md) … [024](./TICKET-024-ux-permissions-dark-responsive.md), [037](./TICKET-037-ui-sidebar-retractable.md) | — |
| Phase 4 qualité | [025](./TICKET-025-pytest-conftest-stable.md) … [027](./TICKET-027-logs-structure.md), [026](./TICKET-026-ci-github-actions.md) | — |
| Phase 5 plans | [031](./TICKET-031-modele-registre-plans-comptables.md) … [036](./TICKET-036-regles-metier-plan-aware.md) | — |
| Polish / doc | [028](./TICKET-028-parametres-societe.md) … [030](./TICKET-030-sync-documentation-roadmap.md) | — |
| Phase 2 Backend (comptabilité) | [001](./TICKET-001-export-pdf-factures.md) … [010](./TICKET-010-reouverture-periode-comptable.md) | `5409aa1` |

## Index

| ID | Fichier | Traité par | Traité le |
|---|---|---|---|
| 011 | [Migration BDD](./TICKET-011-migration-email-verified.md) | Cursor Agent | 2026-06-05 |
| 012 | [Email SMTP](./TICKET-012-email-service-smtp.md) | Cursor Agent | 2026-06-05 |
| 013 | [Auth frontend E2E](./TICKET-013-auth-frontend-e2e.md) | Cursor Agent | 2026-06-05 |
| 025 | [Pytest stable](./TICKET-025-pytest-conftest-stable.md) | Cursor Agent | 2026-06-05 |
| 014 | [UI PDF factures](./TICKET-014-ui-pdf-factures.md) | Cursor Agent | 2026-06-05 |
| 016 | [UI trésorerie](./TICKET-016-ui-tresorerie.md) | Cursor Agent | 2026-06-05 |
| 017–024 | Frontend Phase 3 (rapprochement, périodes, budgets, …) | Cursor Agent | 2026-06-05 |
| 026–030 | CI, logs, paramètres société, budget analytique, docs | Cursor Agent | 2026-06-05 |
| 031–036 | Plans comptables PCG/SYSCOHADA | Cursor Agent | 2026-06-05 |
| 037 | [Sidebar rétractable](./TICKET-037-ui-sidebar-retractable.md) | Cursor Agent | 2026-06-05 |
| 015 | [UI journal audit](./TICKET-015-ui-audit-log.md) | Cursor Agent | 2026-06-05 |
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

## Règle de classement

Quand un ticket passe en statut **terminé** :

1. Mettre à jour **Assigné à / Traité par** dans le fichier ticket.
2. Déplacer `TICKET-NNN-*.md` de `tickets/` vers `tickets/DAM/`.
3. Retirer la ligne de `tickets/STATUS.md` (backlog actif).
4. Ajouter une ligne dans ce fichier (index ci-dessus).
