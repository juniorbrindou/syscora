# Tickets — Syscora

Gestion du backlog par fichiers Markdown.

## Epics

| Epic | Version | Statut | Contenu |
|---|---|---|---|
| **Epic 1 — MVP Syscora** | **v1.0.0** | ✅ Livré | [001–041](./Epic%201/) — comptabilité, auth, CI, PCG/SYSCOHADA |
| **Epic 2 — Complétion post-MVP** | **v2.0.0** | ✅ Livré | [042–073](./Epic%202/) — UI, audit, admin PCG, sécurité |
| **Epic 3 — Multi-tenant & prod** | **v3.0.0** | ✅ Livré | [074–101](./Epic%203/) — isolation tenant, SuperAdmin, ops |

**Backlog actif :** 0 ticket ouvert · prochain numéro **102** (Epic 4 à définir).

## Structure

```
tickets/
├── STATUS.md              ← état backlog + compteurs (source de vérité #1)
├── PHASES.md              ← roadmap par epic et phase
├── TEMPLATE.md            ← modèle nouveau ticket
├── AGENT.md               ← playbook agent
├── PROMPT-LANCEMENT.md
├── TICKET-NNN-*.md        ← tickets actifs uniquement (racine, vide aujourd'hui)
├── Epic 1/                ← archivés 001–041 (v1.0.0)
├── Epic 2/                ← archivés 042–073 (v2.0.0)
└── Epic 3/                ← archivés 074–101 (v3.0.0)
    ├── ARCHITECTURE-MULTITENANT.md
    └── TICKET-NNN-*.md
```

| Dossier | Contenu |
|---|---|
| **`tickets/`** (racine) | Pilotage + tickets **ouverts / en cours / revue** |
| **[Epic 1/](./Epic%201/)** | Epic 1 terminé (001–041) |
| **[Epic 2/](./Epic%202/)** | Epic 2 terminé (042–073) |
| **[Epic 3/](./Epic%203/)** | Epic 3 terminé (074–101) |

## Automation agent

| Fichier | Rôle |
|---|---|
| [STATUS.md](./STATUS.md) | Backlog actif, statuts, journal |
| [PHASES.md](./PHASES.md) | Roadmap complète (Epic 1–3 livrés) |
| [Epic 1/README.md](./Epic%201/README.md) | Index Epic 1 |
| [Epic 2/README.md](./Epic%202/README.md) | Index Epic 2 |
| [Epic 3/README.md](./Epic%203/README.md) | Index Epic 3 |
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
| `ouvert` / `en cours` / `revue` | `tickets/TICKET-NNN-*.md` (racine) |
| `terminé` (Epic 1) | → `tickets/Epic 1/` |
| `terminé` (Epic 2) | → `tickets/Epic 2/` |
| `terminé` (Epic 3) | → `tickets/Epic 3/` |

### Assignation et traitement

| Champ | Quand |
|---|---|
| **Assigné à** / **Assigné le** | Démarrage (`en cours`) |
| **Traité par** / **Traité le** | Livraison (`terminé`) |

## Convention

- Nouveau ticket : copier [TEMPLATE.md](./TEMPLATE.md) → `tickets/TICKET-NNN-titre.md`
- Clôture : déplacer vers `Epic N/` + mettre à jour `STATUS.md` et `Epic N/README.md`
- Branche : `feat/TICKET-NNN-court-resume`
- Commit : `feat(compta): TICKET-NNN description`
