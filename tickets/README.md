# Tickets — Syscora

Gestion du backlog par fichiers Markdown.

## Structure

```
tickets/
├── STATUS.md              ← backlog actif (ouvert / en cours / revue)
├── TEMPLATE.md            ← modèle nouveau ticket
├── AGENT.md               ← playbook agent
├── PROMPT-LANCEMENT.md
├── PHASES.md              ← roadmap phases 1–4
├── TICKET-NNN-*.md        ← tickets en cours (racine)
└── DAM/                   ← Done Archive Module (tickets terminés)
    ├── README.md
    └── TICKET-NNN-*.md
```

| Dossier | Contenu |
|---|---|
| **`tickets/`** (racine) | Tickets **actifs** + fichiers de pilotage |
| **[DAM/](./DAM/)** | Tickets **terminés** (traités et archivés) |

## Automation agent

| Fichier | Rôle |
|---|---|
| [STATUS.md](./STATUS.md) | Backlog actif uniquement |
| [PHASES.md](./PHASES.md) | Roadmap phases 1–4 + ordre recommandé |
| [DAM/README.md](./DAM/README.md) | Index tickets archivés (Phase 2) |
| [AGENT.md](./AGENT.md) | Playbook, décisions produit |
| [PROMPT-LANCEMENT.md](./PROMPT-LANCEMENT.md) | Prompts copier-coller |
| [../.cursor/rules/tickets-workflow.mdc](../.cursor/rules/tickets-workflow.mdc) | Règle Cursor |

## Légende

| Priorité | Signification |
|---|---|
| **P1** | Critique |
| **P2** | Important |
| **P3** | Amélioration |

| Statut | Emplacement |
|---|---|
| `ouvert` / `en cours` / `revue` | `tickets/TICKET-NNN-*.md` |
| `terminé` | → déplacer vers `tickets/DAM/` |

### Assignation et traitement

| Champ | Quand |
|---|---|
| **Assigné à** / **Assigné le** | Démarrage (`en cours`) |
| **Traité par** / **Traité le** | Livraison (`terminé`) |

## Phase 2 backend — archivée (DAM)

10 tickets terminés : [DAM/README.md](./DAM/README.md) (commit `5409aa1`).

## Phases 1, 3, 4 — backlog actif

**20 tickets** (011–030) : voir [PHASES.md](./PHASES.md) et [STATUS.md](./STATUS.md).

| Phase | Tickets | Focus |
|---|---|---|
| **1** | 011–013 | BDD, email SMTP, auth UI |
| **3** | 014–024 | Frontend (PDF, audit, trésorerie, budgets, rapports, UX) |
| **4** | 025–027 | Tests, CI, logs |
| **Polish** | 028–029 | Paramètres société, budget analytique |
| **Doc** | 030 | CLAUDE.md / README |

**Prochain ticket :** [TICKET-011](./TICKET-011-migration-email-verified.md)

## Convention

- Nouveau ticket : copier [TEMPLATE.md](./TEMPLATE.md) → `tickets/TICKET-NNN-titre.md`
- Clôture : déplacer vers `DAM/` + mettre à jour `STATUS.md` et `DAM/README.md`
- Branche : `feat/TICKET-NNN-court-resume`
- Commit : `feat(compta): TICKET-NNN description`
