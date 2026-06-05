# TICKET-007 — Correction comparaison budget vs réalisé

| Champ | Valeur |
|---|---|
| **Priorité** | P3 — Amélioration |
| **Statut** | terminé |
| **Module** | Budget |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

La route `GET /api/budgets/{budget_id}/comparaison` existe et compare `LigneBudget.montant_prevu` aux mouvements du grand livre sur l'exercice. L'audit Phase 2 a identifié **plusieurs défauts de calcul** compromettant la fiabilité du rapport.

## Problème actuel

### Bug 1 — Filtre `is_locked` inversé

```python
# router_budget.py l.214 — ACTUEL (incorrect)
models.EcritureGrandLivre.is_locked == False
```

Les écritures des **périodes clôturées** (`is_locked=True`) sont exclues du réalisé, alors qu'elles représentent la comptabilisation définitive. Le réalisé ne contient que les écritures encore ouvertes — résultat sous-évalué et incohérent.

**Correction :** supprimer ce filtre, ou inclure toutes les écritures (`is_locked` True et False).

### Bug 2 — `axe_id` ignoré

`LigneBudget.axe_id` optionnel n'est pas utilisé : le réalisé agrège tout le compte GL, mélangé entre axes analytiques.

### Bug 3 — Solde net simpliste

Calcul actuel : `debit - credit` pour tous les comptes. Pour un compte de **charge** (classe 6), le réalisé budgétaire attend plutôt `debit - credit` ; pour un compte de **produit** (classe 7), souvent `credit - debit`. Sans ajustement par classe, les écarts sont faussés.

## Objectif

Corriger l'endpoint `comparaison` pour produire un **réalisé comptablement cohérent** avec le budget, par ligne de budget.

## Périmètre

### In scope

1. **Retirer** le filtre `is_locked == False` (inclure toutes écritures de l'exercice).

2. **Filtrage analytique** (si `lb.axe_id` non null) :
   - Joindre `RepartitionAnalytique` / écritures analytiques liées aux lignes GL du compte sur la période.
   - Réalisé = somme ventilée sur l'axe de la ligne budget.
   - Si pas de données analytiques : retourner `montant_realise=0` + warning dans metadata OU fallback compte seul (documenter choix — **recommandation : fallback avec flag `approximation: true`**).

3. **Calcul par classe comptable** :

```python
def montant_realise(debit, credit, numero_compte: str) -> Decimal:
    if numero_compte.startswith(("6", "2", "3", "5")):  # charges, actif, stocks, trésorerie débit
        return debit - credit
    if numero_compte.startswith(("7", "1", "4")):       # produits, capitaux, tiers crédit
        return credit - debit
    return debit - credit  # neutre
```

Affiner selon PCG seed du projet.

4. **Optimisation requête** : remplacer chargement de toutes lignes GL en Python par agrégation SQL `GROUP BY compte_id` (+ axe si applicable).

5. **Réponse enrichie** (non breaking) :

```json
{
  "lignes": [...],
  "meta": {
    "approximation_analytique": false,
    "exercice_debut": "2026-01-01",
    "exercice_fin": "2026-12-31"
  }
}
```

6. Tests pytest :
   - Écriture verrouillée incluse dans réalisé.
   - Compte charge : débit 1000 → réalisé 1000.
   - Compte produit : crédit 500 → réalisé 500.

### Out of scope

- Révisions budgétaires (TICKET-004) — source reste `LigneBudget` post-révision.
- Frontend graphiques.
- Comparaison trimestrielle (type budget TRIMESTRIEL) — ticket futur.

## Critères d'acceptation

- [x] Écritures `is_locked=True` comptées dans le réalisé.
- [x] Écart total cohérent avec balance GL manuelle sur comptes budgetés (test seed).
- [x] Ligne budget avec `axe_id` utilise ventilation analytique ou flag approximation.
- [x] Performance : requête agrégée, pas de `.all()` sur toutes lignes GL en prod.
- [x] Tests régression sur endpoint existant (structure JSON préservée).

## Tâches techniques

1. Créer `backend/budget_service.py` → `compute_realise(db, budget, ligne_budget)`.
2. Refactor `budget_vs_reel()` dans `router_budget.py`.
3. Requête SQLAlchemy avec `func.sum`.
4. Tests + fixture écritures locked/unlocked.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/budget_service.py` | **Nouveau** |
| `backend/router_budget.py` | Refactor comparaison |
| `backend/tests/test_budget_comparaison.py` | **Nouveau** |

## Dépendances

- Module analytique (`RepartitionAnalytique`) doit être compris — lire `router_analytique.py`.
- Indépendant de TICKET-004.

## Risques et notes

- Si peu d'écritures analytiques ventilées, fallback compte seul peut surprendre — exposer `approximation` dans la réponse.
- Valider règles de signe avec un comptable métier sur 2–3 comptes seed.

## Definition of Done

- Test manuel : clôturer période, vérifier que comparaison inclut les montants clôturés.
- Pas de régression sur `total_prevu` / structure existante.
