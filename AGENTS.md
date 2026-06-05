# Syscora — instructions agent

## Traitement autonome du backlog

Pour implémenter les tickets backend Phase 2 sans intervention utilisateur :

1. Lire `tickets/STATUS.md` → prochain ticket (racine `tickets/`, pas `Epic 1/` ni `Epic 2/`)
2. Suivre `tickets/AGENT.md` (ordre, décisions produit, commandes)
3. Appliquer `.cursor/rules/tickets-workflow.mdc`
4. Tickets Epic 1 terminés : `tickets/Epic 1/` · Epic 2 terminés : `tickets/Epic 2/`

Prompts prêts à l'emploi : `tickets/PROMPT-LANCEMENT.md`

## Stack

- Backend : FastAPI, SQLAlchemy, PostgreSQL — `backend/`
- Frontend : Angular 21 standalone — `frontend/`
- API prefix : `/api`

## Conventions

- Réponses : `ApiResponse[T]`, `PaginatedResponse[T]`
- Commits tickets : `feat(compta): TICKET-NNN description`
- Roadmap détaillée : `CLAUDE.md`
