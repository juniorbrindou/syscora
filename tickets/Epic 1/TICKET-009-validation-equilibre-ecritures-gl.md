# TICKET-009 — Validation équilibre débit = crédit (écritures GL)

| Champ | Valeur |
|---|---|
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Grand Livre |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

La roadmap Phase 2 §2b exige : « Validation : total débits == total crédits (contrainte métier) ». Aujourd'hui, `POST /api/grand-livre` accepte des écritures **déséquilibrées** sans contrôle côté API. Seuls les schémas Pydantic valident les types, pas l'équilibre comptable.

## Problème actuel

- Écritures GL avec Σ débit ≠ Σ crédit persistées en base.
- `_generer_ecritures_comptables` (facturation) et paiements génèrent des écritures équilibrées par construction, mais la saisie manuelle ne vérifie rien.
- Rapports (balance, bilan) faussés par écritures invalides.
- TICKET-008 s'appuie sur des écritures fiables.

## Objectif

Imposer la **contrainte d'équilibre** à toute création d'écriture GL (API et générateurs internes), avec tolérance arrondi 0,01 €.

## Périmètre

### In scope

1. **Validator Pydantic** sur `EcritureGLCreate` :

```python
@model_validator(mode="after")
def check_equilibre(self):
    total_debit = sum(l.debit for l in self.lignes)
    total_credit = sum(l.credit for l in self.lignes)
    if abs(total_debit - total_credit) > Decimal("0.01"):
        raise ValueError(
            f"Écriture déséquilibrée : débit={total_debit}, crédit={total_credit}"
        )
    if total_debit == 0:
        raise ValueError("Montant total nul interdit")
    return self
```

2. **Helper partagé** `backend/gl_validation.py` :

```python
def assert_ecriture_equilibree(lignes: list[LigneEcritureCreate]) -> None
```

Utilisé par :
- `router_grand_livre.create_ecriture_gl`
- `facturation_comptable` / `_generer_ecritures_comptables` (TICKET-008)
- `router_paiements` générateur GL

3. **Contrainte ligne** : interdire ligne avec débit > 0 et crédit > 0 simultanément.

4. **Minimum 2 lignes** par écriture.

5. Tests :
   - POST équilibré → 201.
   - POST déséquilibré 100/90 → 422 VALIDATION_ERROR.
   - POST une seule ligne → 422.

### Out of scope

- Contrainte CHECK PostgreSQL en base (optionnel v2 — performance vs rigueur).
- Correction rétroactive écritures déséquilibrées existantes (script audit séparé).
- Validation analytique ventilée 100 %.

## Critères d'acceptation

- [x] Impossible de créer une écriture déséquilibrée via API (422 avec message clair).
- [x] Générateurs facture/paiement passent par le même helper.
- [x] Tolérance 0,01 € pour arrondis (test avec 33.33 + 33.33 + 33.34).
- [x] Erreur au format `ApiResponse` / handler validation existant (`trace_id`, `error_code=VALIDATION_ERROR`).
- [x] Tests pytest dans `tests/test_grand_livre.py` ou fichier dédié.

## Tâches techniques

1. Créer `gl_validation.py`.
2. Enrichir `schemas.EcritureGLCreate` (ou schema local router).
3. Appeler validator dans `create_ecriture_gl` avant insert.
4. Vérifier générateurs existants (facturation, paiements) — ajouter assert ou tests d'intégration.
5. Documenter tolérance dans docstring.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/gl_validation.py` | **Nouveau** |
| `backend/schemas.py` | Validator EcritureGLCreate |
| `backend/router_grand_livre.py` | Appel validation |
| `backend/router_facturation.py` | Assert équilibre |
| `backend/router_paiements.py` | Assert équilibre |
| `backend/tests/test_gl_equilibre.py` | **Nouveau** |

## Dépendances

- Aucune bloquante.
- Prérequis logique pour TICKET-008.

## Risques et notes

- Écritures historiques déséquilibrées : lancer requête audit :

```sql
SELECT e.id, SUM(l.debit)-SUM(l.credit) AS ecart
FROM ecritures_grand_livre e JOIN lignes_ecriture l ON ...
GROUP BY e.id HAVING ABS(SUM(l.debit)-SUM(l.credit)) > 0.01;
```

- Ne pas inclure dans ce ticket la migration corrective.

## Definition of Done

- 100 % des tests grand livre existants passent.
- Nouveaux tests déséquilibre verts.
