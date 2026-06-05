# TICKET-066 — CORS allowlist (SEC-001)

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | sécurité |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / déploiement |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |
| **Référence audit** | [SEC-001](../security_best_practices_report.md) · FASTAPI-CORS-001 |

## Contexte

L'API configure `CORSMiddleware` avec `allow_origins=["*"]` et `allow_credentials=True` dans `backend/main.py`. Cette combinaison est dangereuse et non conforme aux bonnes pratiques OWASP/FastAPI.

## Objectif

Remplacer la configuration CORS permissive par une allowlist explicite des origines frontend (dev + prod), tout en conservant `withCredentials` côté Angular.

## Critères d'acceptation

- [ ] `allow_origins` lit une liste depuis l'environnement (ex. `CORS_ORIGINS`, séparateur virgule)
- [ ] Valeurs par défaut dev : `http://localhost:4200`, proxy nginx prod
- [ ] `allow_credentials=True` conservé uniquement avec allowlist (jamais `*`)
- [ ] `allow_methods` et `allow_headers` restreints au minimum nécessaire (pas `*` si évitable)
- [ ] Documentation `.env.example` ou README backend mise à jour
- [ ] Tests manuels ou pytest : requête preflight depuis origine autorisée / refusée

## Definition of Done

- Correctif `backend/main.py` (+ config env si besoin)
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `backend/main.py`
- `docker-compose.yml` (variable `CORS_ORIGINS` si applicable)
- `README.md` ou `backend/.env.example`
