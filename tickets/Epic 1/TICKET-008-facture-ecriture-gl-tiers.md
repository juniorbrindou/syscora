# TICKET-008 — Lien facture ↔ écriture GL et sous-comptes tiers

| Champ | Valeur |
|---|---|
| **Priorité** | P3 — Amélioration |
| **Statut** | terminé |
| **Module** | Facturation / Grand Livre / Tiers |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-003 (recommandé), TICKET-009 (recommandé) |

## Contexte

La génération d'écritures à l'émission (`_generer_ecritures_comptables` dans `router_facturation.py`) fonctionne mais présente des **lacunes comptables et fonctionnelles** identifiées à l'audit.

## Problème actuel

| Lacune | Impact |
|---|---|
| Échec **silencieux** si journal VTE/ACH ou comptes absents | Facture émise sans écriture, utilisateur non informé |
| Comptes génériques `411000` / `401000` | Pas de suivi par tiers (auxiliaire) |
| Pas de FK `Facture.ecriture_gl_id` | Impossible de naviguer facture → écriture ou annuler proprement |
| Pas de lien inverse écriture → facture | Traçabilité audit impossible |
| Émission sans contrôle période clôturée | TICKET-003 |
| Annulation facture ne supprime/contrepasse pas l'écriture | Incohérence si facture EMISE puis ANNULEE |

## Objectif

Renforcer le cycle **Facture → Écriture GL** avec traçabilité bidirectionnelle, comptes auxiliaires tiers, et gestion d'erreurs explicite.

## Périmètre

### In scope

#### 1. Modèle — colonnes additionnelles

**`Facture`**

| Colonne | Type | Description |
|---|---|---|
| `ecriture_gl_id` | FK nullable → ecritures_grand_livre | Écriture générée à l'émission |

**`Tiers`** (si absent)

| Colonne | Type | Description |
|---|---|---|
| `compte_auxiliaire_id` | FK nullable → comptes_generaux | Sous-compte 411xxx / 401xxx |

Migration Alembic.

#### 2. Comptes auxiliaires

- À la création d'un `Tiers`, option auto-création sous-compte :
  - Client : `411` + suffixe (`411{tiers.id:04d}` ou code tiers)
  - Fournisseur : `401` + suffixe
- Paramètre seed / env `AUTO_CREATE_AUXILIAIRE=true` (défaut true en demo).

#### 3. Génération écriture — comportement corrigé

`_generer_ecritures_comptables` :

1. Appeler `assert_date_ecriture_autorisee` (TICKET-003).
2. Si journal ou compte manquant → **`HTTPException 422`** avec liste des prérequis manquants (plus de `return` silencieux).
3. Utiliser `tiers.compte_auxiliaire_id` ou compte collectif 411/401 par défaut.
4. Stocker `facture.ecriture_gl_id = ecriture.id`.
5. Référence écriture incluant numéro facture : `GL-VTE-{facture.numero}`.

#### 4. Annulation facture enrichie

`PATCH /factures/{id}/annuler` :

- Si statut `EMISE` et `ecriture_gl_id` présent :
  - Si écriture **non verrouillée** : supprimer écriture + lignes (ou contrepassation — **décision : contrepassation si locked**).
  - Si écriture **verrouillée** : HTTP 400 « Impossible d'annuler, période clôturée ».
- Si statut `PAYEE` : refuser annulation (existant ou à ajouter).

#### 5. API — navigation

- `GET /factures/{id}` : inclure `ecriture_gl_id` + option `?include=ecriture` pour détail nested.
- `GET /grand-livre/{id}` : inclure `facture_id` si lié (FK inverse ou recherche par ref).

#### 6. Tests

- Émission → `ecriture_gl_id` peuplé, lignes équilibrées.
- Journal absent → 422.
- Annulation brouillon → pas d'écriture.
- Annulation émise → écriture supprimée.
- Tiers avec auxiliaire → ligne tiers sur sous-compte.

### Out of scope

- Avoir / acompte / escompte.
- Multi-devises facture.
- Numérotation automatique sous-comptes conforme plan comptable client (hors séquence simple).

## Critères d'acceptation

- [x] Migration appliquée, factures existantes avec `ecriture_gl_id` null (OK).
- [x] Émission sans config PCG → erreur 422 explicite, statut reste BROUILLON (transaction rollback).
- [x] Émission OK → facture EMISE + écriture liée + auxiliaire tiers si configuré.
- [x] Annulation EMISE supprime ou contrepasse écriture non locked.
- [x] Impossible annuler si écriture locked.
- [x] Tests pytest ≥ 8 scénarios.

## Tâches techniques

1. Migration + modèles.
2. Service `facturation_comptable.py` extrait de router (testabilité).
3. Logique auxiliaire dans `router_tiers.py` (create/update).
4. Mise à jour seed `main.py` : journaux VTE/ACH + comptes requis.
5. Refactor annulation facture.
6. Schemas Pydantic mis à jour.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/models.py` | FK facture, tiers auxiliaire |
| `backend/migrations/versions/...` | Migration |
| `backend/facturation_comptable.py` | **Nouveau** |
| `backend/router_facturation.py` | Refactor |
| `backend/router_tiers.py` | Auxiliaires |
| `backend/main.py` | Seed journaux/comptes |
| `backend/schemas.py` | Champs response |
| `backend/tests/test_facturation_gl.py` | **Nouveau** |

## Dépendances

- **TICKET-003** : blocage date clôturée à l'émission.
- **TICKET-009** : validation équilibre débit/crédit avant commit écriture.
- **TICKET-002** : audit émission/annulation.

## Risques et notes

- Factures déjà émises sans écriture (legacy) : script de rattrapage optionnel hors scope.
- Contrepassation vs suppression : en période ouverte, suppression OK ; si politique stricte, toujours contrepassation (documenter).

## Definition of Done

- Seed demo permet émission bout-en-bout sans config manuelle.
- OpenAPI à jour sur champs `ecriture_gl_id`.
