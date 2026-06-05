# Statut d'exécution — backlog tickets

> Fichier maintenu par l'agent à chaque transition de ticket.  
> **Prochain ticket à traiter :** — (backlog terminé)

Dernière mise à jour : 2026-06-05

## Prochain ticket

```
Backlog Phase 2 backend : 10/10 tickets terminés.
```

## Tableau de suivi

| Ordre | ID | Titre | Statut | Branche | Terminé le | Commit | Notes |
|---|---|---|---|---|---|---|---|
| 1 | [009](./TICKET-009-validation-equilibre-ecritures-gl.md) | Validation débit = crédit GL | terminé | — | 2026-06-05 | — | gl_validation.py |
| 2 | [003](./TICKET-003-blocage-periode-cloturee.md) | Blocage période clôturée | terminé | — | 2026-06-05 | — | periode_service.py |
| 3 | [002](./TICKET-002-audit-log-transversal.md) | Audit log transversal | terminé | — | 2026-06-05 | — | audit_service.py |
| 4 | [001](./TICKET-001-export-pdf-factures.md) | Export PDF factures | terminé | — | 2026-06-05 | — | ReportLab |
| 5 | [004](./TICKET-004-revision-budget.md) | RevisionBudget | terminé | — | 2026-06-05 | — | migration 0003 |
| 6 | [007](./TICKET-007-budget-vs-realise-correction.md) | Budget vs réalisé (fix) | terminé | — | 2026-06-05 | — | budget_service.py |
| 7 | [005](./TICKET-005-import-ofx-mt940.md) | Import OFX / MT940 | terminé | — | 2026-06-05 | — | import_bancaire/ |
| 8 | [008](./TICKET-008-facture-ecriture-gl-tiers.md) | Facture ↔ GL + auxiliaires | terminé | — | 2026-06-05 | — | migration 0005 |
| 9 | [006](./TICKET-006-rapprochement-bancaire-auto.md) | Rapprochement auto | terminé | — | 2026-06-05 | — | migration 0004 |
| 10 | [010](./TICKET-010-reouverture-periode-comptable.md) | Réouverture période | terminé | — | 2026-06-05 | — | PATCH reouvrir |

## Légende statuts

| Statut | Signification |
|---|---|
| `ouvert` | Non démarré |
| `en cours` | Agent actif dessus |
| `revue` | PR ouverte |
| `terminé` | Implémenté, testé, commité |
| `bloqué` | Arrêt agent — voir Notes |

## Journal

| Date | ID | Action |
|---|---|---|
| 2026-06-05 | ALL | Backlog Phase 2 backend implémenté (10 tickets) |
| 2026-06-05 | — | Chaîne migrations : 0003 → 0004 (rapprochement) → 0005 (facture GL) |

## Déploiement

```powershell
cd backend
alembic upgrade head   # applique 0003, 0004, 0005
pip install -r requirements.txt   # reportlab
pytest tests/ -q
```
