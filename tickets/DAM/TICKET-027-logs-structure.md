# TICKET-027 — Logs structurés

| Champ | Valeur |
|---|---|
| **Phase** | 4 — Qualité |
| **Priorité** | P3 — Amélioration |
| **Statut** | ouvert |
| **Module** | Observabilité |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Objectif

Logging JSON ou structuré (niveau, trace_id, route, durée) aligné sur handlers d'erreur existants.

## Critères d'acceptation

- [ ] Middleware ou filter log avec `trace_id` des réponses erreur
- [ ] Format configurable (text dev / JSON prod via env)
- [ ] Pas de log de mots de passe ou tokens

## Fichiers impactés

- `backend/main.py`
- Module `logging_config.py` (nouveau)
