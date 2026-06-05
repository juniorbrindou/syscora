# Tickets — Phase 2 Backend (Comptabilité)

Backlog détaillé issu de l'audit Phase 2 (juin 2026). Chaque ticket est autonome et prêt à être assigné.

## Automation agent

| Fichier | Rôle |
|---|---|
| [STATUS.md](./STATUS.md) | État courant, prochain ticket, journal |
| [AGENT.md](./AGENT.md) | Playbook, ordre strict, décisions produit |
| [PROMPT-LANCEMENT.md](./PROMPT-LANCEMENT.md) | Prompts copier-coller pour lancer l'agent |
| [../.cursor/rules/tickets-workflow.mdc](../.cursor/rules/tickets-workflow.mdc) | Règle Cursor (always apply) |

**Démarrage rapide :** ouvrir Agents, coller le **Prompt 1** depuis `PROMPT-LANCEMENT.md`.

## Légende

| Priorité | Signification | SLA indicatif |
|---|---|---|
| **P1 — Critique** | Fonctionnalité métier manquante ou conformité | Sprint en cours |
| **P2 — Important** | Lacune significative, risque d'erreur ou de données incohérentes | Sprint +1 |
| **P3 — Amélioration** | Qualité, automatisation, finesse comptable | Backlog |

| Statut | Signification |
|---|---|
| `ouvert` | Non démarré |
| `en cours` | En développement |
| `revue` | PR ouverte, en attente de validation |
| `terminé` | Livré et validé |

## Vue d'ensemble

| ID | Titre | Priorité | Effort | Dépendances |
|---|---|---|---|---|
| [TICKET-001](./TICKET-001-export-pdf-factures.md) | Export PDF des factures | P1 | M | — |
| [TICKET-002](./TICKET-002-audit-log-transversal.md) | Audit log transversal | P1 | M | — |
| [TICKET-003](./TICKET-003-blocage-periode-cloturee.md) | Blocage saisie sur période clôturée | P2 | S | — |
| [TICKET-004](./TICKET-004-revision-budget.md) | Modèle et API RevisionBudget | P2 | M | — |
| [TICKET-005](./TICKET-005-import-ofx-mt940.md) | Import bancaire OFX et MT940 | P2 | M | — |
| [TICKET-006](./TICKET-006-rapprochement-bancaire-auto.md) | Rapprochement bancaire automatique | P3 | L | TICKET-005 (recommandé) |
| [TICKET-007](./TICKET-007-budget-vs-realise-correction.md) | Correction comparaison budget vs réalisé | P3 | S | — |
| [TICKET-008](./TICKET-008-facture-ecriture-gl-tiers.md) | Lien facture ↔ GL et sous-comptes tiers | P3 | M | TICKET-003 (recommandé) |
| [TICKET-009](./TICKET-009-validation-equilibre-ecritures-gl.md) | Validation débit = crédit (écritures GL) | P2 | S | — |
| [TICKET-010](./TICKET-010-reouverture-periode-comptable.md) | Réouverture contrôlée d'une période | P3 | S | TICKET-003 |

**Effort :** S = 1–2 j · M = 3–5 j · L = 5–8 j

## Ordre d'implémentation recommandé

```mermaid
flowchart TD
    T003[TICKET-003 Blocage période]
    T009[TICKET-009 Équilibre GL]
    T002[TICKET-002 Audit log]
    T001[TICKET-001 Export PDF]
    T004[TICKET-004 RevisionBudget]
    T007[TICKET-007 Budget vs réalisé]
    T005[TICKET-005 Import OFX/MT940]
    T008[TICKET-008 Facture ↔ GL]
    T006[TICKET-006 Rapprochement auto]
    T010[TICKET-010 Réouverture période]

    T003 --> T008
    T003 --> T010
    T009 --> T008
    T005 --> T006
    T002 -.-> T003
    T002 -.-> T001
```

1. **Fondations intégrité** : TICKET-003, TICKET-009
2. **Traçabilité & livrables** : TICKET-002, TICKET-001
3. **Budget** : TICKET-004, TICKET-007
4. **Trésorerie** : TICKET-005, TICKET-006
5. **Finesse facturation** : TICKET-008
6. **Administration** : TICKET-010

## Tickets frontend associés (Phase 3 — à créer ultérieurement)

Les tickets backend ci-dessus impliquent des écrans Angular non couverts ici :

- Aperçu / téléchargement PDF facture → TICKET-001
- Journal d'audit (filtres, pagination) → TICKET-002
- Upload OFX/MT940 + UI rapprochement → TICKET-005, TICKET-006
- Révisions budgétaires → TICKET-004
- Graphique budget vs réalisé corrigé → TICKET-007

## Convention de nommage

- Fichiers : `TICKET-NNN-titre-kebab-case.md`
- Branches Git suggérées : `feat/TICKET-NNN-court-resume`
- Commits : `feat(compta): TICKET-NNN description`
