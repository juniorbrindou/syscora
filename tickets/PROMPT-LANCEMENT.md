# Prompts de lancement — copier-coller

Utiliser en **Agent mode** (fenêtre Agents recommandée pour sessions longues).

---

## Prompt 1 — Traiter tout le backlog (autonome)

```
Traite le backlog tickets backend de manière autonome.

Instructions :
- Suis .cursor/rules/tickets-workflow.mdc
- Lis tickets/STATUS.md puis tickets/AGENT.md
- Commence par le « Prochain ticket » indiqué dans STATUS.md
- Enchaîne ticket par ticket dans l'ordre strict de AGENT.md
- Commit après chaque ticket terminé (feat(compta): TICKET-NNN ...)
- Mets à jour tickets/STATUS.md et les critères d'acceptation
- Ne me pose pas de questions sauf blocage explicite (AGENT.md)
- Ne push pas et n'ouvre pas de PR sauf demande explicite

Environnement : pytest dans backend/ ; DATABASE_URL dans backend/.env
```

---

## Prompt 2 — Un seul ticket (session courte)

```
Implémente le prochain ticket ouvert du backlog Syscora.

Suis .cursor/rules/tickets-workflow.mdc, tickets/STATUS.md et tickets/AGENT.md.
Un seul ticket. Commit si terminé. Stop après ce ticket.
```

---

## Prompt 3 — Ticket spécifique

```
Implémente TICKET-00N en suivant tickets/TICKET-00N-*.md (ou tickets/Epic 1/ / Epic 2/ si archivé).

Workflow : .cursor/rules/tickets-workflow.mdc + tickets/AGENT.md
Commit : feat(compta): TICKET-00N ...
Mets à jour STATUS.md. Stop après ce ticket.
```

---

## Prompt 4 — Reprise après interruption

```
Reprends le backlog tickets là où il s'est arrêté.

1. Lis tickets/STATUS.md (ligne en cours ou Prochain ticket)
2. git status + git log -3
3. Continue ou reprends le ticket en cours
4. Suis tickets/AGENT.md pour le workflow complet
```

---

## Prompt 5 — Avec PR automatique

```
Traite le backlog tickets de manière autonome (AGENT.md + STATUS.md).

Après chaque ticket terminé :
- commit feat(compta): TICKET-NNN ...
- git push -u origin HEAD
- gh pr create --title "TICKET-NNN: titre" --body "Voir tickets/TICKET-NNN-*.md"

Enchaîne jusqu'à blocage ou fin du backlog.
```

---

## Paramètres Cursor recommandés

Avant une session autonome :

1. **Agent mode** activé
2. **Auto-run** terminal autorisé pour `pytest`, `git`, `pip`, `alembic`
3. **Réseau** autorisé si installation de dépendances (ReportLab, ofxparse, etc.)

## Arrêter l'agent

```
Stop le traitement tickets. Résume l'état dans STATUS.md et liste ce qui reste.
```
