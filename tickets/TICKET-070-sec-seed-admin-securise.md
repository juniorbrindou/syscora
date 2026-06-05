# TICKET-070 — Sécuriser le seed compte admin (SEC-005)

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
| **Référence audit** | [SEC-005](../security_best_practices_report.md) |

## Contexte

Au premier démarrage, `_seed_db()` crée `admin@syscora.com` avec mot de passe fixe `Admin@2024` (`main.py:71-78`, `seeders/orchestrator.py`). Risque de prise de contrôle si l'instance est exposée sans rotation.

## Objectif

Empêcher l'utilisation de credentials admin prévisibles en production tout en gardant un parcours dev/test documenté.

## Critères d'acceptation

- [ ] En `ENV=production` : mot de passe admin initial via `ADMIN_INITIAL_PASSWORD` obligatoire (ou seed admin désactivé)
- [ ] Mot de passe généré aléatoirement loggé **une seule fois** au premier boot dev si non fourni
- [ ] Documenter rotation obligatoire au premier login ou via CLI
- [ ] Tests/conftest conservent un admin de test isolé (pas le mot de passe prod)
- [ ] README ou doc déploiement : section « premier admin »

## Definition of Done

- `main.py` + seeder alignés ; pytest vert
- Ticket `terminé` → archivé `tickets/Epic 2/`

## Fichiers impactés

- `backend/main.py`
- `backend/seeders/orchestrator.py`
- `backend/tests/conftest.py`
- `README.md`
