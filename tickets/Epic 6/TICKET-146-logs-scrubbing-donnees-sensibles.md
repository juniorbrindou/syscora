# TICKET-146 — Scrubbing données sensibles dans les logs

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Backend qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Logs |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 141 |

## Contexte

Les logs structurés JSON de `logging_config.py` enregistrent `tenant`, `path`, `method`, `status_code`, `duration_ms`. Le `path` peut contenir des query params sensibles (ex. `/api/tiers?email=client@example.com`). En cas de log d'un corps de requête (mode debug), des mots de passe ou tokens pourraient être loggés.

De plus, les détails d'erreur (stack traces, `trace_id`) sont exposés via `EXPOSE_ERROR_DETAILS=true` en dev — mais si une instance dev est accessible publiquement, ces détails fuient.

## Objectif

Mettre en place un filtre de log qui masque les champs sensibles avant sérialisation, et valider que `EXPOSE_ERROR_DETAILS` ne peut pas être `true` en production.

## Critères d'acceptation

- [ ] `logging_config.py` : ajout d'un `logging.Filter` nommé `SensitiveDataFilter`
  - Masque les valeurs des query params nommés `password`, `token`, `secret`, `key`, `email` → `***`
  - Tronque les `path` à 200 chars max pour éviter les query strings trop longues
- [ ] `config.py` : si `IS_PRODUCTION and EXPOSE_ERROR_DETAILS` → warning au démarrage (pas exit, mais log ERROR)
- [ ] `SensitiveDataFilter` appliqué à tous les handlers du logger `syscora.api`
- [ ] Test pytest : vérifier que le path `/api/auth/login?password=secret` logge `***` à la place du mot de passe
- [ ] Test pytest : vérifier que `EXPOSE_ERROR_DETAILS=true` en production génère un log WARNING

## Definition of Done

- Aucun mot de passe, token ou secret visible dans les logs prod
- Filter documenté dans `CLAUDE.md` section logs

## Fichiers impactés

- `backend/logging_config.py`
- `backend/config.py`
- `backend/tests/test_logging_security.py` (créer)
