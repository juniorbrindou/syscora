# Tickets — Syscora

Gestion du backlog par fichiers Markdown.

## Structure

```
tickets/
├── STATUS.md              ← backlog actif (ouvert / en cours / revue)
├── TEMPLATE.md            ← modèle nouveau ticket
├── AGENT.md               ← playbook agent
├── PROMPT-LANCEMENT.md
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
| [DAM/README.md](./DAM/README.md) | Index des tickets archivés |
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

10 tickets terminés (commit `5409aa1`) : [DAM/README.md](./DAM/README.md).

## Phase 3 frontend — à créer

Nouveaux tickets à placer à la **racine** `tickets/` tant qu'ils ne sont pas terminés :

- Aperçu / téléchargement PDF facture
- Journal d'audit (UI)
- Upload OFX/MT940 + rapprochement (UI)
- Révisions budgétaires (UI)
- Graphique budget vs réalisé

## Convention

- Nouveau ticket : copier [TEMPLATE.md](./TEMPLATE.md) → `tickets/TICKET-NNN-titre.md`
- Clôture : déplacer vers `DAM/` + mettre à jour `STATUS.md` et `DAM/README.md`
- Branche : `feat/TICKET-NNN-court-resume`
- Commit : `feat(compta): TICKET-NNN description`
