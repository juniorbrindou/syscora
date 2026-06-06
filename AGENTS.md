# Syscora — instructions agent

## Traitement autonome du backlog

Pour implémenter les tickets sans intervention utilisateur :

1. Lire `tickets/STATUS.md` → prochain ticket ouvert (fichier à la **racine** `tickets/`)
2. Suivre `tickets/AGENT.md` (ordre, décisions produit, commandes)
3. Appliquer `.cursor/rules/tickets-workflow.mdc`
4. Tickets terminés archivés dans `tickets/Epic 1/`, `Epic 2/` ou `Epic 3/`

Prompts prêts à l'emploi : `tickets/PROMPT-LANCEMENT.md`

**État actuel (v3.0.0) :** 101 tickets livrés, backlog vide. Nouveau ticket → copier `tickets/TEMPLATE.md`, numéroter à partir de **102** (Epic 4).

## Stack

- Backend : FastAPI, SQLAlchemy, PostgreSQL multi-tenant — `backend/`
- Frontend : Angular 21 standalone — `frontend/`
- Master DB + tenant registry : `master_database.py`, `tenant_registry.py`, `cli_admin.py`
- API prefix : `/api` · en-tête tenant : `X-Tenant-ID`

## Conventions

- Réponses : `ApiResponse[T]`, `PaginatedResponse[T]`
- Commits tickets : `feat(compta): TICKET-NNN description`
- Roadmap et architecture : `CLAUDE.md`, `tickets/PHASES.md`
