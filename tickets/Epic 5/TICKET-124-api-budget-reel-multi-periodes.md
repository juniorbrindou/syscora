# TICKET-124 — API comparaison budget vs réel multi-périodes

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 3 — Backend rapports |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Backend / API |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-09 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-09 |
| **Dépendances** | 122 |

## Contexte

La comparaison budget/réel existante (`/api/budget/{id}/comparaison`) porte sur un seul budget à un instant T. Les managers ont besoin d'une vision **multi-périodes** : évolution mois par mois sur un exercice complet, comparaison N vs N-1, et écart budget/réel par période.

## Objectif

Ajouter un endpoint de comparaison budget/réel multi-périodes et un endpoint d'évolution N vs N-1.

## Critères d'acceptation

- [ ] Endpoint `GET /api/rapports/analytique/budget-reel` avec paramètres :
  - `annee` (int, requis) — exercice fiscal
  - `budget_id` (int, optionnel) — si non fourni, prend le budget actif de l'exercice
  - `axe_id` (int, optionnel) — filtrer sur un axe
  - `granularite` (enum : `MOIS` | `TRIMESTRE`, défaut `MOIS`)

- [ ] Structure de réponse `BudgetReelMultiPeriodesResponse` :
  ```json
  {
    "data": {
      "annee": 2025,
      "budget_nom": "Budget 2025",
      "periodes": [
        {
          "label": "Janvier 2025",
          "date_debut": "2025-01-01",
          "date_fin": "2025-01-31",
          "prevu": 12000.00,
          "realise": 10500.00,
          "ecart": -1500.00,
          "taux_realisation": 87.5,
          "comptes": [
            {
              "compte_code": "606100",
              "compte_nom": "Fournitures",
              "prevu": 5000.00,
              "realise": 4200.00,
              "ecart": -800.00
            }
          ]
        }
      ],
      "cumul": {
        "prevu": 120000.00,
        "realise": 95000.00,
        "ecart": -25000.00,
        "taux_realisation": 79.2
      }
    }
  }
  ```

- [ ] Endpoint `GET /api/rapports/analytique/evolution-n-n1` avec paramètres :
  - `annee` (int, requis) — N
  - `axe_id` (int, optionnel)
  - `granularite` (enum : `MOIS` | `TRIMESTRE`, défaut `MOIS`)
  - Retourne les réalisés N et N-1 côte à côte avec écart et variation en %

- [ ] `taux_realisation` = `(realise / prevu * 100)` arrondi 1 décimale ; null si prevu = 0
- [ ] `ecart` = `realise - prevu` (négatif = sous-réalisation)
- [ ] La granularité TRIMESTRE regroupe janvier+février+mars → "T1 2025", etc.
- [ ] Si aucun budget actif pour l'exercice : retourner les réalisés sans colonne budget (prevu = null)
- [ ] `pytest` : couvrir exercice complet 12 mois, trimestres, cas sans budget, N vs N-1

## Definition of Done

- Rapport cohérent avec les données budget et écritures existantes
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/router_rapports.py` ou `backend/router_rapports_analytiques.py`
- `backend/tests/test_rapport_budget_reel.py` (nouveau)
