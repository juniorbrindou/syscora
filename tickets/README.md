# Tickets — Syscora

Gestion du backlog par fichiers Markdown.

## Epics

| Epic | Version | Statut | Contenu |
|---|---|---|---|
| **Epic 1 — MVP Syscora** | **v1.0.0** | ✅ Livré (tag `v1.0.0`) | Tickets [001–041](./Epic%201/) — comptabilité générale, analytique de base, auth, CI, plans PCG/SYSCOHADA |
| **Epic 2 — Complétion post-MVP** | **v2.0.0** | ✅ Livré | [042–073](./Epic%202/) |
| **Epic 3 — Multi-tenant & prod** | **v3.0.0** | ✅ Livré | [074–101](./Epic%203/) |
| **Epic 4 — Répartition auto** | **v4.0.0** (cible) | 🔄 Backlog actif | [102–115](./STATUS.md) |

## Structure

```
tickets/
├── STATUS.md              ← backlog actif Epic 2 (ouvert / en cours / revue)
├── TEMPLATE.md            ← modèle nouveau ticket
├── AGENT.md               ← playbook agent
├── PROMPT-LANCEMENT.md
├── PHASES.md              ← roadmap Epic 1 (livré) + Epic 2 (actif)
├── TICKET-NNN-*.md        ← tickets Epic 2 en cours (racine)
├── Epic 1/                ← tickets Epic 1 terminés (001–041, v1.0.0)
│   ├── README.md
│   └── TICKET-NNN-*.md
└── Epic 2/                ← tickets Epic 2 terminés (042+, à venir)
    ├── README.md
    └── TICKET-NNN-*.md
```

| Dossier | Contenu |
|---|---|
| **`tickets/`** (racine) | Tickets **Epic 2 actifs** + fichiers de pilotage |
| **[Epic 1/](./Epic%201/)** | **Epic 1** — tickets **terminés** (001–041, MVP v1.0.0) |
| **[Epic 2/](./Epic%202/)** | **Epic 2** — tickets **terminés** (042+) |

## Automation agent

| Fichier | Rôle |
|---|---|
| [STATUS.md](./STATUS.md) | Backlog actif Epic 2 uniquement |
| [PHASES.md](./PHASES.md) | Roadmap Epic 1 (archivé) + Epic 2 + ordre recommandé |
| [Epic 1/README.md](./Epic%201/README.md) | Index Epic 1 (001–041, tag v1.0.0) |
| [Epic 2/README.md](./Epic%202/README.md) | Index Epic 2 (042+) |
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
| `terminé` (Epic 1) | → `tickets/Epic 1/` |
| `terminé` (Epic 2) | → `tickets/Epic 2/` |

### Assignation et traitement

| Champ | Quand |
|---|---|
| **Assigné à** / **Assigné le** | Démarrage (`en cours`) |
| **Traité par** / **Traité le** | Livraison (`terminé`) |

## Epic 1 — MVP v1.0.0 (livré)

**41 tickets** archivés dans [Epic 1/](./Epic%201/) — tag git **`v1.0.0`**.

| Lot | Tickets | Focus |
|---|---|---|
| Backend comptabilité | 001–010 | PDF, audit, périodes, budgets, trésorerie, GL |
| Core & auth | 011–013 | BDD, email SMTP, auth UI |
| Frontend Phase 3 | 014–024, 037–041 | PDF, audit, trésorerie, budgets, rapports, UX, polish factures/sidebar |
| Qualité & ops | 025–027, 026 | Tests, CI, logs |
| Polish backend | 028–029 | Paramètres société (API), budget analytique |
| Documentation | 030 | Roadmap repo |
| Plans comptables | 031–036 | PCG + SYSCOHADA, seeders, règles plan-aware |

**Prochaine étape :** [Epic 2 — STATUS.md](./STATUS.md)

## Convention

- Nouveau ticket Epic 2 : copier [TEMPLATE.md](./TEMPLATE.md) → `tickets/TICKET-NNN-titre.md` (Epic = 2)
- Clôture Epic 2 : déplacer vers `Epic 2/` + mettre à jour `STATUS.md` et `Epic 2/README.md`
- Branche : `feat/TICKET-NNN-court-resume`
- Commit : `feat(compta): TICKET-NNN description`
