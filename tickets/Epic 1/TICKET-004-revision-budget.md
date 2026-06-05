# TICKET-004 — Modèle et API RevisionBudget

| Champ | Valeur |
|---|---|
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Budget |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

La roadmap Phase 2 §2f prévoit trois modèles : `Budget`, `LigneBudget`, **`RevisionBudget`**. Seuls les deux premiers existent (`models.py` l.421–447) avec un router CRUD et une comparaison budget vs réalisé. Il n'y a **aucune trace** de révisions budgétaires (avenants, virements, reports).

## Problème actuel

- Impossible d'historiser les modifications d'un budget après validation.
- Pas de numéro de révision, motif, auteur, ni snapshot des montants avant/après.
- Un budget verrouillé (`is_locked`) ne peut être corrigé que par suppression (interdite si locked) — blocage métier.

## Objectif

Introduire `RevisionBudget` pour enregistrer les **avenants** à un budget existant, avec traçabilité et application contrôlée sur les `LigneBudget`.

## Périmètre

### In scope

#### Modèle `RevisionBudget`

| Colonne | Type | Description |
|---|---|---|
| `id` | PK | |
| `budget_id` | FK → budgets | Budget parent |
| `numero` | String | Ex. `REV-2026-001` auto |
| `libelle` | String | Motif court |
| `commentaire` | Text, nullable | Détail |
| `statut` | String | `BROUILLON` \| `VALIDEE` \| `ANNULEE` |
| `user_id` | FK → users | Auteur |
| `validated_at` | DateTime, nullable | |
| `created_at` | DateTime | |

#### Modèle `LigneRevisionBudget`

| Colonne | Type | Description |
|---|---|---|
| `id` | PK | |
| `revision_id` | FK | |
| `ligne_budget_id` | FK, nullable | Ligne existante modifiée ; null si nouvelle ligne |
| `compte_id` | FK | |
| `axe_id` | FK, nullable | |
| `montant_avant` | Numeric | Snapshot ; 0 si création |
| `montant_apres` | Numeric | Nouvelle valeur |
| `action` | String | `MODIFICATION` \| `AJOUT` \| `SUPPRESSION` |

#### API (`router_budget.py` ou `router_revision_budget.py`)

| Méthode | Route | Description |
|---|---|---|
| GET | `/budgets/{id}/revisions` | Liste paginée |
| POST | `/budgets/{id}/revisions` | Créer brouillon avec lignes |
| GET | `/revisions/{id}` | Détail |
| PATCH | `/revisions/{id}/valider` | Appliquer sur `LigneBudget` + statut VALIDEE |
| PATCH | `/revisions/{id}/annuler` | Statut ANNULEE |

**Règles métier :**

- Budget parent `is_locked` requis pour créer une révision (avenant sur budget approuvé).
- Validation atomique : transaction SQL met à jour `LigneBudget.montant_prevu` selon `montant_apres`.
- Impossible de valider une révision si budget parent supprimé.
- Permission : `budgets.write`.

#### Migration Alembic

- `revisions_budget` + `lignes_revision_budget`.

#### Tests

- Créer budget + lignes, lock, créer révision MODIFICATION, valider → montant ligne mis à jour.
- Révision brouillon non appliquée tant que non validée.

### Out of scope

- Workflow multi-niveaux d'approbation (manager + DAF).
- Révisions automatiques depuis import Excel.
- Frontend graphique (Phase 3).

## Critères d'acceptation

- [x] Migration appliquée sans perte de données budgets existants.
- [x] CRUD révisions conforme aux routes ci-dessus.
- [x] Validation révision met à jour `LigneBudget` de façon atomique.
- [x] Numéro révision unique par budget (`REV-{budget_id}-{seq}`).
- [x] Audit log sur validation → couvert par TICKET-002 si livré en parallèle.
- [x] OpenAPI documenté.

## Tâches techniques

1. Modèles SQLAlchemy + relationships `Budget.revisions`.
2. Schémas Pydantic `RevisionBudgetCreate`, `LigneRevisionCreate`, responses.
3. Migration Alembic `xxxx_add_revision_budget.py`.
4. Router + enregistrement dans `main.py`.
5. Tests `tests/test_revision_budget.py`.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/models.py` | + RevisionBudget, LigneRevisionBudget |
| `backend/schemas.py` | DTOs révision |
| `backend/router_budget.py` ou nouveau router | Routes |
| `backend/main.py` | Include router |
| `backend/migrations/versions/...` | Migration |
| `backend/tests/test_revision_budget.py` | Tests |

## Dépendances

- Indépendant.
- TICKET-007 (budget vs réalisé) devrait utiliser montants **post-révisions** — déjà le cas si `LigneBudget` est source de vérité.

## Risques et notes

- Définir si plusieurs révisions VALIDEE peuvent coexister (oui, historique complet).
- `SUPPRESSION` : retirer la `LigneBudget` ou mettre montant à 0 ? → **Décision produit :** `montant_prevu = 0`, ligne conservée (AGENT.md).

## Definition of Done

- Migration + rollback testés.
- 3 scénarios pytest verts (création, validation, annulation).
