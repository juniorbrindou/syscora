# TICKET-025 — Stabilisation pytest et conftest

| Champ | Valeur |
|---|---|
| **Phase** | 4 — Qualité |
| **Priorité** | P2 — Important |
| **Statut** | ouvert |
| **Module** | Tests backend |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-011 |

## Contexte

Tests API échouent quand le lifespan FastAPI interroge PostgreSQL réel ou colonnes manquantes. Fixtures dupliquées (`api_client` vs `client`).

## Objectif

Suite pytest fiable en CI et local sans PostgreSQL obligatoire (SQLite in-memory).

## Périmètre

- Désactiver/neutraliser seed PostgreSQL au TestClient (pattern `api_client` existant)
- `admin_user` fixture : `is_email_verified=True` par défaut dans conftest
- Unifier fixtures auth headers
- Documenter `pytest tests/ -q` dans README backend

## Critères d'acceptation

- [ ] `pytest tests/` passe en local sans `.env` PostgreSQL
- [ ] ≥ 90 % des tests existants verts
- [ ] Pas de régression sur tests unitaires purs (gl_validation, periode_service)

## Fichiers impactés

- `backend/tests/conftest.py`
- Tests utilisant lifespan override
