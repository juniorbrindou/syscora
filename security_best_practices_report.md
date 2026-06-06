# Rapport de sécurité — Syscora

**Date :** 2026-06-05  
**Périmètre :** Backend FastAPI (Python 3.11) + Frontend Angular 21 (TypeScript)  
**Références :** `python-fastapi-web-server-security.md`, `javascript-general-web-frontend-security.md`

---

## Résumé exécutif

Syscora dispose déjà de **fondations solides** : hachage bcrypt, JWT avec allowlist d'algorithme, cookies HttpOnly, RBAC par permissions, rate limiting sur l'authentification, validation Pydantic sur la plupart des entrées, et contrôles sur les imports bancaires (taille, extension).

Les principaux risques identifiés concernent la **configuration CORS dangereuse**, l'**absence de protection CSRF** sur une API authentifiée par cookies, la **fuite d'informations internes** dans les handlers d'erreur, des **identifiants par défaut** au seed, et l'**absence de durcissement HTTP** (CSP, en-têtes de sécurité) côté nginx. Aucune vulnérabilité d'injection SQL ou d'exécution de commandes n'a été détectée dans le code applicatif audité.

**Priorité immédiate :** corriger CORS, ajouter CSRF (ou basculer exclusivement sur Bearer header), masquer les détails d'erreur en production, et durcir le déploiement (SECRET_KEY, désactivation docs, compte admin par défaut).

---

## Points positifs

| Domaine | Détail |
|---|---|
| Mots de passe | bcrypt via Passlib (`auth.py:37-46`) |
| JWT | Signature HS256, claim `type`, blacklist, rotation refresh (`auth.py:81-99`, `router_auth.py:159-184`) |
| Cookies | `HttpOnly`, `SameSite=Lax`, `Secure` conditionnel en prod (`router_auth.py:51-67`) |
| SECRET_KEY | Refus de démarrer en prod avec la clé par défaut (`auth.py:23-28`) |
| Autorisation | `PermissionChecker` sur les routers métier |
| Rate limiting | Login, forgot-password, verify-email (`auth.py:172-191`) |
| Uploads | Limite 10 Mo + extensions autorisées (`router_tresorerie.py:26-58`) |
| Énumération email | Réponses neutres sur forgot-password / resend-verification |

---

## Findings — Critique

### SEC-001 — CORS `allow_origins=["*"]` avec `allow_credentials=True`

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-CORS-001 |
| **Sévérité** | Critique |
| **Fichier** | `backend/main.py:162-168` |

**Evidence :**

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Impact :** Configuration CORS invalide et dangereuse : avec credentials, les navigateurs ne doivent pas accepter `*` ; en pratique cela force une posture permissive ou des contournements qui exposent les cookies de session à des origines non contrôlées.

**Fix :** Allowlist explicite des origines frontend (`FRONTEND_URL`, domaines prod/staging) ; `allow_credentials=True` uniquement si nécessaire.

**Mitigation :** Restreindre l'API au réseau interne / VPN en attendant le correctif.

---

### SEC-002 — Fuite de stack traces / exceptions internes aux clients

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-DEPLOY-002 |
| **Sévérité** | Critique (production) |
| **Fichier** | `backend/main.py:238-246` |

**Evidence :**

```python
body = schemas.ErrorResponse(
    message="Une erreur interne est survenue...",
    error=schemas.ErrorDetail(code="INTERNAL_SERVER_ERROR", detail=str(exc)),
    trace_id=trace,
)
```

**Impact :** Un attaquant peut provoquer des erreurs 500 et récupérer chemins de fichiers, requêtes SQL, noms de modules — facilitant l'exploitation ciblée.

**Fix :** Logger `str(exc)` côté serveur uniquement ; renvoyer `detail=None` ou message générique en production (`ENV == "production"`).

---

## Findings — Élevé

### SEC-003 — Authentification par cookie sans protection CSRF

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-CSRF-001 |
| **Sévérité** | Élevé |
| **Fichiers** | `backend/router_auth.py:51-67`, `frontend/src/app/interceptors/auth.interceptor.ts:4-6` |

**Evidence :** Cookies `access_token` / `refresh_token` HttpOnly + `withCredentials: true` sur toutes les requêtes API, sans token CSRF synchronizer.

**Impact :** Un site malveillant peut déclencher des requêtes POST/PATCH/DELETE authentifiées depuis le navigateur de la victime (SameSite=Lax ne couvre pas tous les scénarios cross-site POST).

**Fix :** Double-submit cookie CSRF, header `X-CSRF-Token`, ou basculer l'auth API exclusivement sur `Authorization: Bearer` (sans cookie) + SameSite Strict.

**Mitigation :** `SameSite=Strict` sur les cookies si l'UX le permet ; validation `Origin`/`Referer` sur les mutations.

---

### SEC-004 — Jeton d'accès exposé dans le corps JSON **et** en cookie

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-AUTH-002 |
| **Sévérité** | Élevé |
| **Fichier** | `backend/router_auth.py:81-82` |

**Evidence :**

```python
token_data = schemas.Token(access_token=token, user=schemas.UserResponse.model_validate(user))
return schemas.ApiResponse[schemas.Token](data=token_data)
```

**Impact :** Le JWT est lisible par JavaScript via la réponse JSON (logs proxy, extensions, XSS futur), alors que l'objectif des cookies HttpOnly est justement de l'isoler.

**Fix :** Ne pas renvoyer `access_token` dans le body si l'auth repose sur les cookies ; renvoyer uniquement `user`.

---

### SEC-005 — Compte administrateur par défaut au seed

| Champ | Valeur |
|---|---|
| **Rule ID** | — (bonne pratique déploiement) |
| **Sévérité** | Élevé (production) |
| **Fichiers** | `backend/main.py:71-78`, `backend/seeders/orchestrator.py:54` |

**Evidence :** `admin@syscora.com` / `Admin@2024` créé automatiquement si la BDD est vide.

**Impact :** Prise de contrôle immédiate si l'instance est exposée sans changement de mot de passe.

**Fix :** Mot de passe aléatoire via variable d'environnement obligatoire en prod ; forcer changement au premier login ; désactiver le seed admin en prod.

---

### SEC-006 — Mot de passe temporaire envoyé en clair par email

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-RESP-001 |
| **Sévérité** | Élevé |
| **Fichiers** | `backend/router_users.py:80-86`, `backend/email_service.py:83-100` |

**Evidence :** `send_verification_email(..., user_data.password)` inclut le mot de passe dans le corps de l'email.

**Impact :** Exposition du secret dans la boîte mail, logs SMTP, relais intermédiaires.

**Fix :** Lien d'activation avec token à usage unique ; l'utilisateur définit son mot de passe via un formulaire sécurisé (comme reset-password).

---

## Findings — Moyen

### SEC-007 — OpenAPI / Swagger exposés publiquement

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-OPENAPI-001 |
| **Sévérité** | Moyen |
| **Fichier** | `backend/main.py:155-160`, `backend/main.py:273-275` |

**Evidence :** `FastAPI(...)` sans `docs_url=None` ; route `/` renvoie `"docs": "/docs"`.

**Impact :** Cartographie complète de l'API pour un attaquant.

**Fix :** Désactiver `/docs`, `/redoc`, `/openapi.json` en production ou les protéger par auth / allowlist réseau.

---

### SEC-008 — Absence de validation Host (`TrustedHostMiddleware`)

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-HOST-001 |
| **Sévérité** | Moyen |
| **Fichier** | `backend/main.py` (absent) |

**Impact :** Risque de cache poisoning / génération d'URLs basées sur un `Host` arbitraire (liens email, callbacks).

**Fix :** `TrustedHostMiddleware(allowed_hosts=[...])` en production.

---

### SEC-009 — Erreurs de validation exposent la structure Pydantic complète

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-VALID-001 |
| **Sévérité** | Moyen |
| **Fichier** | `backend/main.py:222-235` |

**Evidence :** `detail=str(errors)` dans la réponse 422.

**Impact :** Fuite de schéma interne et aide à la reconnaissance.

**Fix :** Message humanisé côté client ; loguer `errors` côté serveur uniquement.

---

### SEC-010 — Rate limiting en mémoire (non partagé entre workers)

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-LIMITS-001 |
| **Sévérité** | Moyen |
| **Fichier** | `backend/auth.py:147-191` |

**Impact :** Avec plusieurs workers Uvicorn ou plusieurs conteneurs, la limite est contournable (brute-force login distribué).

**Fix :** Redis / middleware rate-limit au reverse proxy (nginx `limit_req`).

---

### SEC-011 — Endpoint `/auth/refresh` sans rate limiting

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-LIMITS-001 |
| **Sévérité** | Moyen |
| **Fichier** | `backend/router_auth.py:119-186` |

**Impact :** Énumération / abus de refresh tokens.

**Fix :** Appliquer `rate_limit_token_auth` ou limite IP similaire au login.

---

### SEC-012 — `UserCreate` sans validation de robustesse du mot de passe

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-VALID-001 |
| **Sévérité** | Moyen |
| **Fichier** | `backend/schemas.py:58-62` |

**Evidence :** `ProfilePasswordChange` et `ResetPasswordRequest` imposent ≥ 8 caractères ; `UserCreate` non.

**Impact :** Création de comptes avec mots de passe faibles par un admin ou via intégration.

**Fix :** Réutiliser le même `@field_validator` sur `UserCreate.password`.

---

### SEC-013 — Absence d'en-têtes de sécurité HTTP (nginx)

| Champ | Valeur |
|---|---|
| **Rule ID** | FASTAPI-HEADERS-001 / JS-CSP-001 |
| **Sévérité** | Moyen |
| **Fichier** | `frontend/nginx.conf` |

**Evidence :** Pas de `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`.

**Impact :** Surface XSS / clickjacking accrue ; pas de defense-in-depth.

**Fix :** Ajouter les en-têtes dans nginx ; CSP stricte sur `script-src` (self + nonce si besoin).

---

### SEC-014 — Identifiants séquentiels exposés dans l'API publique

| Champ | Valeur |
|---|---|
| **Rule ID** | General — Incrementing IDs |
| **Sévérité** | Moyen |
| **Fichiers** | `backend/schemas.py:66`, routes `/{id}` |

**Impact :** Énumération de ressources (factures, users, tiers) si l'autorisation objet est insuffisante sur une route.

**Fix :** Vérifier l'autorisation objet sur chaque route `{id}` ; à terme UUID publics.

**Note :** Les routers audités utilisent `PermissionChecker` ; risque surtout si une route oublie le contrôle objet.

---

### SEC-015 — Credentials PostgreSQL en clair dans docker-compose

| Champ | Valeur |
|---|---|
| **Rule ID** | — |
| **Sévérité** | Moyen (dev/staging) |
| **Fichier** | `docker-compose.yml:12-14, 32-35` |

**Impact :** Acceptable en dev local ; dangereux si le fichier est déployé tel quel en production.

**Fix :** Secrets via `.env` / Docker secrets ; ne pas committer les mots de passe prod.

---

## Findings — Faible

### SEC-016 — ECharts chargé depuis CDN sans SRI

| Champ | Valeur |
|---|---|
| **Rule ID** | JS-SRI-001 |
| **Sévérité** | Faible |
| **Fichier** | `frontend/src/index.html:17` |

**Evidence :** `<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>` sans `integrity`.

**Fix :** Ajouter SRI + `crossorigin`, ou self-host ECharts dans le bundle Angular.

---

### SEC-017 — Profil utilisateur en `localStorage`

| Champ | Valeur |
|---|---|
| **Rule ID** | JS-STORAGE-001 |
| **Sévérité** | Faible |
| **Fichier** | `frontend/src/app/services/auth.service.ts:21-29` |

**Evidence :** `syscora_user` (email, rôle, permissions) en localStorage — pas le JWT.

**Impact :** En cas de XSS, exfiltration du profil et des permissions effectives.

**Fix :** Ne stocker que en mémoire (signal) ; recharger via `/api/auth/me` au boot.

---

### SEC-018 — Proxy dev sans contrainte d'origine

| Champ | Valeur |
|---|---|
| **Rule ID** | — |
| **Sévérité** | Faible (dev uniquement) |
| **Fichier** | `frontend/proxy.conf.json` |

**Note :** Normal en développement ; ne pas réutiliser cette config en production.

---

## Matrice de priorisation

| ID | Sévérité | Effort estimé | Action recommandée |
|---|---|---|---|
| SEC-001 | Critique | S | Allowlist CORS |
| SEC-002 | Critique | S | Masquer exceptions prod |
| SEC-003 | Élevé | M | CSRF ou auth Bearer-only |
| SEC-004 | Élevé | S | Retirer token du body JSON |
| SEC-005 | Élevé | S | Seed admin sécurisé |
| SEC-006 | Élevé | M | Supprimer MDP en email |
| SEC-007 | Moyen | S | Désactiver Swagger prod |
| SEC-013 | Moyen | M | En-têtes nginx + CSP |

---

## Prochaines étapes

1. Corriger SEC-001 et SEC-002 (impact immédiat, diff minimal).
2. Traiter SEC-003 / SEC-004 (modèle d'authentification cohérent).
3. Durcir le déploiement (SEC-005, SEC-007, SEC-008, SEC-013).
4. Renforcer les contrôles secondaires (SEC-010 à SEC-012).

Demandez si vous souhaitez que je commence les correctifs — un finding à la fois, avec commits ciblés.
