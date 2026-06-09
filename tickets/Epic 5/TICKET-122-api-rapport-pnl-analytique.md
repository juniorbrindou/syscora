# TICKET-122 — API rapport P&L analytique par axe/section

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
| **Dépendances** | 119 |

## Contexte

Le module de rapports existant (`router_rapports.py`) fournit balance, résultat, bilan et FEC, mais tous au niveau du grand livre général. Il n'existe aucun rapport exploitant les données analytiques (axes, sections, répartitions). Epic 4 ayant livré l'engine de répartition automatique, les données analytiques sont désormais riches — il faut les visualiser.

## Objectif

Ajouter dans `router_rapports.py` (ou créer `router_rapports_analytiques.py`) les endpoints de rapport P&L analytique segmenté par axe et section.

## Critères d'acceptation

- [ ] Endpoint `GET /api/rapports/analytique/pnl` avec paramètres :
  - `date_debut` (date, requis)
  - `date_fin` (date, requis)
  - `axe_id` (int, optionnel) — filtrer sur un axe spécifique
  - `section_id` (int, optionnel) — filtrer sur une section spécifique
  - `groupe_par` (enum : `AXE` | `SECTION` | `COMPTE`, défaut : `AXE`)

- [ ] Structure de réponse `PnlAnalytiqueResponse` :
  ```json
  {
    "data": {
      "date_debut": "2025-01-01",
      "date_fin": "2025-12-31",
      "lignes": [
        {
          "axe_code": "CC-IT",
          "axe_nom": "Centre Coûts IT",
          "section_code": "DEV",
          "section_nom": "Développement",
          "compte_code": "606100",
          "compte_nom": "Fournitures informatiques",
          "compte_type": "CHARGE",
          "total_debit": 15000.00,
          "total_credit": 0.00,
          "charges": 15000.00,
          "produits": 0.00,
          "solde": -15000.00
        }
      ],
      "totaux": {
        "total_charges": 45000.00,
        "total_produits": 80000.00,
        "resultat_net": 35000.00
      },
      "nb_ecritures": 127
    }
  }
  ```

- [ ] La requête SQL agrège `EcritureAnalytique` en JOIN avec `CompteAnalytique`, `AxeAnalytique`, `SectionAnalytique`
- [ ] Comptes de type `CHARGE` : le solde est `DEBIT - CREDIT` (positif = charge réelle)
- [ ] Comptes de type `PRODUIT` : le solde est `CREDIT - DEBIT` (positif = produit réel)
- [ ] `resultat_net = total_produits - total_charges`
- [ ] Prise en compte des `RepartitionAnalytique` issues d'Epic 4 (les répartitions comptent comme des écritures analytiques normales)
- [ ] Temps de réponse < 2s pour 10 000 écritures analytiques (index sur `date_ecriture` + `tenant_id`)
- [ ] Endpoint export : `GET /api/rapports/analytique/pnl/export?format=xlsx` (délégué au ticket 125)
- [ ] `pytest` : tests avec fixtures de données variées (charges, produits, axe mixte)

## Definition of Done

- Endpoint fonctionnel, données cohérentes avec la balance analytique manuelle
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/router_rapports.py` ou `backend/router_rapports_analytiques.py` (nouveau)
- `backend/main.py` (si nouveau router)
- `backend/tests/test_rapport_pnl.py` (nouveau)
