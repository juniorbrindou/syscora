# Tickets — Syscora

Gestion du backlog par fichiers Markdown.

## Epics

| Epic | Version | Statut | Contenu |
|---|---|---|---|
| **Epic 1 — MVP Syscora** | **v1.0.0** | ✅ Livré (tag `v1.0.0`) | Tickets [001–041](./Epic%201/) — comptabilité générale, analytique de base, auth, CI, plans PCG/SYSCOHADA |
| **Epic 2 — Complétion post-MVP** | **v2.0.0** | ✅ Livré | [042–073](./Epic%202/) |
| **Epic 3 — Multi-tenant & prod** | **v3.0.0** | ✅ Livré | [074–101](./Epic%203/) |
| **Epic 4 — Répartition auto** | **v4.0.0** | ✅ Livré | [102–115](./Epic%204/) |
| **Epic Fix 1 — Correctifs** | **v4.0.x** | 🔄 Actif | [116+](./Epic%20Fix%201/) — 1 bug = 1 ticket |
| **Epic 5 — Reporting & Clôture** | **v5.0.0** | ✅ Livré | [117–138](./Epic%205/) — rapports analytiques, clôture, avoirs, relances |
| **Epic 6 — Sécurité & Qualité** | **v6.0.0** | 🔲 Backlog | [139–155](./Epic%206/) — secrets, permissions, subscriptions, Docker, Nginx, backup |

## Structure

```
tickets/
├── STATUS.md              ← statut global (tous Epics livrés)
├── TEMPLATE.md            ← modèle nouveau ticket
├── AGENT.md               ← playbook agent
├── PROMPT-LANCEMENT.md
├── PHASES.md              ← roadmap (Epics 1–4 livrés + Fix 1 actif)
├── TICKET-116-*.md        ← tickets Fix 1 ouverts (116+)
├── Epic 1/                ← tickets Epic 1 terminés (001–041, v1.0.0)
│   ├── README.md
│   └── TICKET-NNN-*.md
├── Epic 2/                ← tickets Epic 2 terminés (042–073)
├── Epic 3/                ← tickets Epic 3 terminés (074–101)
├── Epic 4/                ← tickets Epic 4 terminés (102–115)
└── Epic Fix 1/            ← tickets Fix 1 terminés (116+) + TEMPLATE-FIX.md
```

| Dossier | Contenu |
|---|---|
| **`tickets/`** (racine) | Fichiers de pilotage + [STATUS.md](./STATUS.md) |
| **[Epic 1/](./Epic%201/)** | **Epic 1** — tickets **terminés** (001–041, MVP v1.0.0) |
| **[Epic 2/](./Epic%202/)** | **Epic 2** — tickets **terminés** (042+) |

## Automation agent

| Fichier | Rôle |
|---|---|
| [STATUS.md](./STATUS.md) | Statut global — Epic Fix 1 actif (116+) |
| [PHASES.md](./PHASES.md) | Roadmap Epic 1–4 + Fix 1 |
| [Epic Fix 1/README.md](./Epic%20Fix%201/README.md) | Index correctifs (1 bug = 1 ticket) |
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

- **Epic Fix 1 (bug)** : copier [Epic Fix 1/TEMPLATE-FIX.md](./Epic%20Fix%201/TEMPLATE-FIX.md) → `tickets/TICKET-NNN-titre.md` (à partir de **116**)
- Clôture Fix : déplacer vers `Epic Fix 1/` + maj `STATUS.md` et `Epic Fix 1/README.md`
- Branche Fix : `fix/TICKET-NNN-court-titre` · Commit : `fix(module): TICKET-NNN description`
- Feature Epic N : copier [TEMPLATE.md](./TEMPLATE.md) · branche `feat/…` · commit `feat(…)`
