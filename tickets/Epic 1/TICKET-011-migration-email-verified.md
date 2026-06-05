# TICKET-011 — Migration BDD et alignement schéma

| Champ | Valeur |
|---|---|
| **Phase** | 1 — Core |
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Module** | Infrastructure / BDD |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

Le modèle `User.is_email_verified` existe dans `models.py` mais **aucune migration Alembic** ne l’ajoute. Les tests et environnements PostgreSQL échouent (`UndefinedColumn`). Les migrations 0003–0005 (Phase 2) doivent aussi être appliquées en prod.

## Objectif

Aligner schéma ORM et base PostgreSQL via migrations versionnées et documenter la procédure de déploiement.

## Périmètre

### In scope

- Migration Alembic `is_email_verified` sur `users` (défaut `false`, admin seed `true`)
- Vérifier chaîne `0001` → `0005` (révisions budget, rapprochement, facture GL)
- Script ou section doc : `alembic upgrade head` + rollback test
- Mettre à jour `backend/README` ou `tickets/PHASES.md` § déploiement

### Out of scope

- Données multi-tenant
- Migration de données historiques hors Syscora

## Critères d'acceptation

- [x] `alembic upgrade head` sur BDD vierge crée toutes les tables/colonnes
- [x] Login admin seed fonctionne avec `is_email_verified=true`
- [x] Plus d’erreur `is_email_verified n'existe pas` sur PostgreSQL local
- [x] `downgrade` documenté pour la migration ajoutée

## Dépendances

- Aucune (premier ticket Phase 1)

## Fichiers impactés

- `backend/migrations/versions/0006_*.py` (nouveau)
- Documentation déploiement

## Livrables

- `backend/migrations/versions/0006_add_is_email_verified.py` — fusion têtes `0005` + `0ccdeae0814c`, colonne `is_email_verified`, UPDATE admins
- `tickets/PHASES.md` § Déploiement migrations
