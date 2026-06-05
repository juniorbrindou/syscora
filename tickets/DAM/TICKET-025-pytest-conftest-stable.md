# TICKET-025 — Stabilisation pytest et conftest

| Champ | Valeur |
|---|---|
| **Phase** | 4 — Qualité |
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Tests backend |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-011 |

## Critères d'acceptation

- [x] `pytest tests/` passe en local sans `.env` PostgreSQL
- [x] ≥ 90 % des tests existants verts (144/144)
- [x] Pas de régression sur tests unitaires purs (gl_validation, periode_service)

## Livrables

- `conftest.py` : neutralisation `_seed_db`, `is_email_verified=True`, alias `api_client`
- Suppression fixtures dupliquées dans 8 fichiers de tests
- `backend/README.md` — doc pytest
- Tests auth E2E backend (verify, reset, resend)
