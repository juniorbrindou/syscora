# Backend Syscora — tests

## Prérequis

```powershell
cd backend
pip install -r requirements.txt
```

Les tests utilisent **SQLite en mémoire** : PostgreSQL n'est pas requis pour `pytest`.

## Lancer la suite

```powershell
cd backend
pytest tests/ -q
```

Tests ciblés :

```powershell
pytest tests/test_auth.py -q
pytest tests/test_gl_validation.py -q
```

## Fixtures (`tests/conftest.py`)

- `client` / `api_client` — TestClient sans seed PostgreSQL au démarrage
- `admin_user` / `comptable_user` — utilisateurs avec `is_email_verified=True`
- `auth_headers` — en-tête Bearer prêt à l'emploi
