# TICKET-147 — Borner les queries sans limit sur les tables croissantes

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Backend qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Performance |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Plusieurs endpoints retournent potentiellement des milliers de lignes sans borne de taille :
- `GET /api/audit-logs` : limite à 200 rows mais pas de cap absolu côté service
- `GET /api/relances` : aucun `limit` par défaut dans `router_relances.py`
- `GET /api/ecritures` avec des filtres larges sur des grandes DB
- Exports CSV/Excel : génèrent des fichiers en mémoire sans borne — un export de 100k lignes peut saturer la RAM

Sur un SaaS avec des tenants actifs pendant plusieurs années, ces tables dépasseront facilement 50k–500k lignes.

## Objectif

Ajouter des bornes de sécurité sur toutes les queries sans `limit`, et limiter la taille des exports.

## Critères d'acceptation

### Queries API
- [ ] `router_relances.py` : ajouter `skip: int = Query(0, ge=0)` + `limit: int = Query(50, ge=1, le=500)` → réponse `PaginatedResponse`
- [ ] `router_avoirs.py` : même traitement si absent
- [ ] `audit-logs` : cap absolu à `limit=200` déjà présent → vérifier que le service ne contourne pas
- [ ] Toute route retournant une liste complète sans paramètre de pagination → ajouter `limit` avec max 1000

### Exports
- [ ] `export_service.py` : ajouter un paramètre `max_rows=10_000` — si la query dépasse ce seuil, retourner une erreur 413 avec message explicite
- [ ] Log WARNING si export > 5000 lignes

### Tests
- [ ] Test : `GET /api/relances` sans params → réponse paginée avec `total` et `data` bornés
- [ ] Test : export avec mock de 15000 lignes → 413 retourné

## Definition of Done

- Aucun endpoint ne retourne une liste non bornée
- Exports limités à 10 000 lignes avec message d'erreur approprié

## Fichiers impactés

- `backend/router_relances.py`
- `backend/router_avoirs.py`
- `backend/export_service.py`
- `backend/router_ecritures.py` (vérification)
- `backend/tests/test_pagination_limits.py` (créer)
