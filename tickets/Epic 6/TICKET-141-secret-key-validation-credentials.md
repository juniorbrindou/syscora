# TICKET-141 — Validation SECRET_KEY + blocage prod + rotation credentials

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Sécurité critique |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Config |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

L'audit a identifié trois problèmes CRITIQUES liés aux secrets :

1. `SECRET_KEY` par défaut (`syscora-super-secret-key-change-this-in-production-2024`) est hardcodée dans `auth.py` et `tenant_middleware.py` — un attaquant connaissant cette valeur peut forger n'importe quel JWT
2. L'appkey Gmail (`agdlsqdhqkdblwsv`) est en clair dans `backend/.env` — elle doit être révoquée immédiatement
3. Les mots de passe admin/superadmin (`Admin@2024`, `SuperAdmin@2024`) sont triviaux et commitables

## Objectif

- Bloquer le démarrage de l'API si `SECRET_KEY` est la valeur par défaut en mode production
- Supprimer tous les secrets hardcodés du code source
- Documenter la procédure de rotation des credentials

## Critères d'acceptation

- [ ] `backend/auth.py` : ajout d'un check au démarrage — si `IS_PRODUCTION and SECRET_KEY == <default>` → `sys.exit(1)` avec message clair
- [ ] `backend/tenant_middleware.py` : le fallback secret hardcodé est remplacé par `os.getenv("SECRET_KEY")` sans valeur par défaut codée en dur
- [ ] `backend/.env` : les credentials Gmail sont remplacés par des placeholders (`SMTP_PASSWORD=CHANGE_ME`)
- [ ] `backend/.env.example` créé avec tous les champs requis et des valeurs placeholder
- [ ] `backend/config.py` : fonction `validate_production_config()` appelée au démarrage
- [ ] `CLAUDE.md` mis à jour : mention de la procédure de génération de clé (`python -c "import secrets; print(secrets.token_urlsafe(64))"`)
- [ ] Test pytest : `test_secret_key_validation` vérifie que le démarrage échoue avec clé par défaut en prod

## Definition of Done

- App démarre normalement en dev avec clé par défaut
- App refuse de démarrer en prod avec clé par défaut
- `.env` ne contient plus aucun secret réel (remplacés par placeholders)
- `.env.example` committé dans le repo

## Fichiers impactés

- `backend/auth.py` (check démarrage)
- `backend/config.py` (fonction validate_production_config)
- `backend/tenant_middleware.py` (supprimer secret hardcodé)
- `backend/.env` (remplacer credentials)
- `backend/.env.example` (créer)
- `backend/tests/test_config_security.py` (créer)
- `CLAUDE.md`

## Notes de sécurité

⚠️ **Action immédiate requise** : révoquer le token Gmail App Password visible dans `.env` via https://myaccount.google.com/apppasswords avant de créer ce ticket en prod. Générer un nouveau token après avoir appliqué le fix.
