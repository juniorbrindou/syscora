# TICKET-006 — Rapprochement bancaire automatique

| Champ | Valeur |
|---|---|
| **Priorité** | P3 — Amélioration |
| **Statut** | terminé |
| **Module** | Trésorerie |
| **Effort estimé** | L (5–8 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-005 (recommandé) |

## Contexte

Le rapprochement actuel est **100 % manuel** : `PATCH /api/transactions/{tx_id}/reconcilier?ecriture_gl_id=…` lie une transaction à une écriture GL choisie par l'utilisateur, sans contrôle de montant ni algorithme de suggestion.

Le lettrage automatique dans `router_paiements.py` concerne les comptes tiers (411/401), **pas** le rapprochement bancaire (512 ↔ relevé).

## Problème actuel

- Charge manuelle élevée sur comptes à fort volume.
- Aucune proposition de match.
- Pas de vérification cohérence montant/sens entre transaction et écriture GL.
- Champ `TransactionBancaire.ecriture_gl_id` pointe vers `EcritureGrandLivre`, pas vers une ligne 512 spécifique — granularité insuffisante pour multi-lignes.

## Objectif

Fournir un **moteur de rapprochement automatique** qui propose et/ou exécute des rapprochements entre transactions bancaires non rapprochées et lignes d'écritures GL sur le compte 512 lié au compte bancaire.

## Périmètre

### In scope

#### 1. Endpoint suggestions

```
POST /api/comptes-bancaires/{id}/rapprochement/suggestions
Body: { date_debut?, date_fin?, montant_tolerance?: 0.01 }
Response: {
  suggestions: [
    {
      transaction_id: int,
      ligne_ecriture_id: int,   # nouveau ou existant selon modèle
      score: float,             # 0–100
      criteres: ["montant", "date", "libelle"]
    }
  ],
  unmatched_transactions: int,
  unmatched_lignes: int
}
```

#### 2. Endpoint exécution auto

```
POST /api/comptes-bancaires/{id}/rapprochement/auto
Body: { score_min?: 90, dry_run?: false }
Response: { matched: int, skipped: int, details: [...] }
```

#### 3. Règles de matching (par score décroissant)

| Critère | Points | Détail |
|---|---|---|
| Montant exact | 40 | `tx.montant` vs `|debit - credit|` ligne GL compte 512 |
| Sens cohérent | 20 | DEBIT tx ↔ débit ligne (ou crédit selon convention banque) |
| Date ± 3 jours | 20 | `date_operation` vs `date_ecriture` |
| Libellé similarité | 20 | Ratio Levenshtein ou tokens communs (seuil 0.6) |

**Seuil auto-match par défaut :** score ≥ 90 et montant exact.

#### 4. Validations à l'exécution

- Transaction déjà `is_reconciled` → skip.
- Ligne GL déjà rapprochée (nouveau flag `LigneEcriture.is_reconciled_bancaire` ou table pivot) → skip.
- Montant hors tolérance → jamais auto, suggestion seulement.

#### 5. Modèle de données (option retenue à documenter en PR)

**Option A — Table pivot `RapprochementBancaire`**

```
transaction_id | ligne_ecriture_id | score | mode (AUTO|MANUEL) | created_at | user_id
```

Avantages : historique, multi-lignes futures.

**Option B — Conserver `ecriture_gl_id` sur transaction** + validation montant agrégé écriture.

→ Recommandation **Option A** pour précision comptable.

#### 6. Renforcer rapprochement manuel existant

- Vérifier montant ligne vs transaction avant `is_reconciled = True`.
- HTTP 400 si écart > tolérance sans override explicite `force=true`.

### Out of scope

- Rapprochement partiel (montant fractionné).
- IA / ML sur libellés.
- UI Angular matching drag-and-drop (Phase 3).

## Critères d'acceptation

- [x] Suggestions retournées pour jeu de test seed (5 tx, 5 lignes GL, 3 matchs évidents).
- [x] Auto-match avec `score_min=90` rapproche uniquement les cas exacts.
- [x] `dry_run=true` ne modifie pas la base.
- [x] Rapprochement manuel refuse montant incohérent (sans `force`).
- [x] Migration si table pivot ajoutée.
- [x] Tests pytest couvrant score, dry_run, idempotence double exécution.
- [x] Audit log sur exécution auto (TICKET-002).

## Tâches techniques

1. Analyser lien `CompteBancaire.compte_gl_id` → filtrer `LigneEcriture` où `compte_id = compte_gl_id`.
2. Implémenter `matching_service.py` avec scoring.
3. Migration + modèle pivot si Option A.
4. Routes dans `router_tresorerie.py`.
5. Seed de demo dans `main.py` ou fixture test.
6. Documenter convention sens DEBIT/CREDIT banque vs comptabilité.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/matching_service.py` ou `import_bancaire/matching.py` | **Nouveau** |
| `backend/models.py` | Pivot rapprochement (si Option A) |
| `backend/router_tresorerie.py` | 2 routes + durcissement manuel |
| `backend/migrations/versions/...` | Migration |
| `backend/tests/test_rapprochement.py` | **Nouveau** |

## Dépendances

- TICKET-005 : références `reference_banque` plus fiables améliorent le matching par libellé.
- Compte GL 512 correctement configuré sur `CompteBancaire`.

## Risques et notes

- **Faux positifs** : privilégier dry_run par défaut en UI ; backend `dry_run=false` réservé admin.
- Écritures GL multi-lignes : matcher au niveau **ligne** 512, pas écriture entière.
- Performance : indexer `(compte_id, date)` sur lignes si volume > 10k.

## Definition of Done

- Démo script ou test d'intégration bout-en-bout import CSV → suggestions → auto-match.
- Documentation algorithme scoring dans le ticket ou README module.
