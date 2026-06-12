# TICKET-144 — PermissionChecker granulaire sur routes factures / avoirs / relances

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Sécurité critique |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Permissions |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Audit de `routers/facturation/factures.py` révèle que plusieurs routes utilisent `Depends(get_current_user)` au lieu de `Depends(PermissionChecker(Permission.FACTURES_READ/WRITE))`. Conséquence : un utilisateur authentifié sans permission factures peut lire ou créer des factures.

Même problème potentiel sur `router_avoirs.py` et `router_relances.py` qui ont été créés récemment.

## Objectif

Remplacer tous les `Depends(get_current_user)` par `Depends(PermissionChecker(Permission.X))` approprié sur les routes métier sensibles des modules factures, avoirs et relances.

## Cartographie des corrections

| Router | Route | Correction |
|---|---|---|
| factures.py | `GET /` | `FACTURES_READ` |
| factures.py | `GET /{id}` | `FACTURES_READ` |
| factures.py | `POST /` | `FACTURES_WRITE` |
| factures.py | `PUT /{id}` | `FACTURES_WRITE` |
| factures.py | `DELETE /{id}` | `FACTURES_DELETE` |
| factures.py | `POST /{id}/emettre` | `FACTURES_WRITE` |
| factures.py | `POST /{id}/export` | `EXPORT_READ` |
| avoirs.py | `GET /` | `FACTURES_READ` |
| avoirs.py | `POST /` | `FACTURES_WRITE` |
| avoirs.py | `POST /{id}/emettre` | `FACTURES_WRITE` |
| avoirs.py | `POST /{id}/annuler` | `FACTURES_WRITE` |
| relances.py | `GET /` | `FACTURES_READ` |
| relances.py | `POST /` | `FACTURES_WRITE` |

## Critères d'acceptation

- [ ] Toutes les routes listées ci-dessus utilisent `PermissionChecker` avec la permission appropriée
- [ ] `get_current_user` sans vérification de permission ne subsiste que sur les routes volontairement ouvertes à tous les authentifiés (ex. `/api/me`)
- [ ] Tests pytest ajoutés : un `comptable` sans permission `FACTURES_WRITE` reçoit 403 sur `POST /factures`
- [ ] Tests pytest : un `manager` avec permission `FACTURES_READ` reçoit 200 sur `GET /factures`
- [ ] Aucune régression sur les tests existants

## Definition of Done

- Audit complet des 3 routers effectué
- Toutes les routes corrigées
- Tests de permission ajoutés (min. 6 nouveaux tests)

## Fichiers impactés

- `backend/routers/facturation/factures.py`
- `backend/router_avoirs.py`
- `backend/router_relances.py`
- `backend/tests/test_permissions_factures.py` (créer)
