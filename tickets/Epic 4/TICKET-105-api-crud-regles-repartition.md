# TICKET-105 — API CRUD règles de répartition

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 2 — Backend API |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / API |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-104 |

## Contexte

Les règles doivent être paramétrables avant exécution. CRUD REST tenant-aware (session `get_db` existante).

## Objectif

Créer `backend/router_regles_repartition.py` :

| Méthode | Route | Description |
|---|---|---|
| GET | `/api/regles-repartition` | Liste paginée (filtre `is_active`) |
| GET | `/api/regles-repartition/{id}` | Détail + lignes |
| POST | `/api/regles-repartition` | Créer règle + lignes |
| PUT | `/api/regles-repartition/{id}` | Modifier |
| DELETE | `/api/regles-repartition/{id}` | Soft-delete ou désactivation |
| POST | `/api/regles-repartition/{id}/duplicate` | Dupliquer rèle |

Validation : somme pourcentages = 100 % pour type `FIXE` ; poids > 0 pour type `PROPORTIONNEL`.

## Critères d'acceptation

- [ ] Router enregistré dans `main.py` sous `/api`
- [ ] Permissions : `ANALYTIQUE_READ` (list/get), `ANALYTIQUE_WRITE` (mutations)
- [ ] Réponses `ApiResponse` / `PaginatedResponse`
- [ ] Validation Pydantic alignée architecture 102
- [ ] Tests pytest : CRUD happy path + erreurs (somme ≠ 100 %, axe inconnu)
- [ ] Entrée audit log sur create/update/delete

## Definition of Done

- OpenAPI documente les endpoints
- 100 % critères cochés

## Fichiers impactés

- `backend/router_regles_repartition.py` (nouveau)
- `backend/main.py`
- `backend/tests/test_regles_repartition_api.py` (nouveau)
