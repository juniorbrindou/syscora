# TICKET-123 — API balance analytique segmentée

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 3 — Backend rapports |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Backend / API |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-09 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-09 |
| **Dépendances** | 122 |

## Contexte

La balance existante (`/api/rapports/balance`) agrège les écritures du grand livre général. Il n'existe pas de balance analytique : regroupement des écritures analytiques par compte, avec ventilation par axe ou section. Cet outil est essentiel pour les managers souhaitant voir le détail des mouvements par centre de coûts.

## Objectif

Ajouter un endpoint de balance analytique segmentée, avec possibilité de segmenter par axe, section ou compte.

## Critères d'acceptation

- [ ] Endpoint `GET /api/rapports/analytique/balance` avec paramètres :
  - `date_debut` (date, requis)
  - `date_fin` (date, requis)
  - `axe_id` (int, optionnel)
  - `section_id` (int, optionnel)
  - `compte_type` (enum : `CHARGE` | `PRODUIT` | `NEUTRE`, optionnel)
  - `avec_solde_nul` (bool, défaut false) — inclure comptes à solde zéro

- [ ] Structure de réponse `BalanceAnalytiqueResponse` :
  ```json
  {
    "data": {
      "lignes": [
        {
          "compte_id": 12,
          "compte_code": "606100",
          "compte_nom": "Fournitures info",
          "compte_type": "CHARGE",
          "axe_code": "CC-IT",
          "section_code": "DEV",
          "solde_debit_cumul": 15000.00,
          "solde_credit_cumul": 0.00,
          "solde_net": 15000.00,
          "nb_ecritures": 8
        }
      ],
      "totaux": {
        "total_debit": 60000.00,
        "total_credit": 60000.00,
        "equilibre": true
      }
    }
  }
  ```

- [ ] La balance est équilibrée si `total_debit == total_credit` (tolérance 0.01€)
- [ ] Tri par défaut : `compte_code ASC`, puis `axe_code ASC`, puis `section_code ASC`
- [ ] Support de la segmentation hiérarchique : si `axe_id` fourni sans `section_id`, retourner toutes les sections de l'axe
- [ ] Endpoint export : `GET /api/rapports/analytique/balance/export?format=xlsx` (délégué au ticket 125)
- [ ] `pytest` : vérifier l'équilibre débit/crédit, le filtrage par axe, le filtrage par type de compte

## Definition of Done

- Balance analytique cohérente avec les écritures saisies
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/router_rapports.py` ou `backend/router_rapports_analytiques.py`
- `backend/tests/test_rapport_balance_analytique.py` (nouveau)
