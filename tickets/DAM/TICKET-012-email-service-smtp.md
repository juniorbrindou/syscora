# TICKET-012 — Email service production (SMTP)

| Champ | Valeur |
|---|---|
| **Phase** | 1 — Core |
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Module** | Auth / Notifications |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-011 |

## Contexte

`email_service.py` est partiellement implémenté. Les flux verify-email, reset password et resend verification nécessitent un envoi réel en dev/staging/prod.

## Objectif

Service email configurable par variables d’environnement, avec templates HTML/texte pour verification et reset.

## Périmètre

### In scope

- Variables : `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `FRONTEND_URL`
- Envoi verify-email et reset-password (liens vers Angular)
- Mode dev : log console ou Mailhog si SMTP absent
- Tests unitaires mock SMTP

### Out of scope

- SMS, notifications push
- Templates multilingues

## Critères d'acceptation

- [x] Inscription / resend → email reçu (ou log dev explicite)
- [x] Reset password → lien valide vers `/reset-password?token=…`
- [x] Verify email → lien vers `/verify-email?token=…`
- [x] Aucun secret commité

## Fichiers impactés

- `backend/email_service.py`
- `backend/router_auth.py`
- `backend/tests/test_email_service.py`

## Livrables

- Refactor `email_service.py` : `FRONTEND_URL`, `SMTP_FROM`, envoi centralisé, logs structurés en mode dev
- Tests mock SMTP dans `tests/test_email_service.py`
