# TICKET-067 — Masquer erreurs internes en production (SEC-002)

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | sécurité |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |
| **Référence audit** | [SEC-002](../security_best_practices_report.md) · FASTAPI-DEPLOY-002 |

## Contexte

Le handler générique `generic_exception_handler` renvoie `detail=str(exc)` au client (`backend/main.py:238-246`). Un attaquant peut provoquer des 500 et récupérer chemins, requêtes SQL ou détails internes.

## Objectif

Ne jamais exposer le détail technique des exceptions non gérées aux clients en production ; conserver le logging serveur avec `trace_id`.

## Critères d'acceptation

- [ ] En `ENV=production` : réponse 500 avec message générique, `error.detail` absent ou non sensible
- [ ] En dev/test : comportement actuel ou détail optionnel via flag explicite
- [ ] `logger.exception` conserve stack trace + `trace_id` côté serveur
- [ ] Handler validation 422 : ne pas renvoyer `str(errors)` brut en prod (message humanisé uniquement)
- [ ] Test pytest vérifiant qu'une exception simulée ne fuit pas de chaîne interne en mode prod

## Definition of Done

- Correctif handlers dans `backend/main.py`
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `backend/main.py`
- `backend/tests/` (test handler erreurs)
