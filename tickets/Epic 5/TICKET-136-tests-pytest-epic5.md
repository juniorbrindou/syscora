# TICKET-136 — Tests pytest : clôture, rapports, exports, avoirs

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 10 — Qualité |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Backend / Tests |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 121, 122, 123, 124, 125, 126, 127 |

## Contexte

Chaque ticket backend (119–127) a créé ses propres tests unitaires. Ce ticket ajoute les tests d'intégration transversaux, les fixtures de données de démo Epic 5, et valide la cohérence globale du système.

## Objectif

Compléter la couverture pytest pour Epic 5 avec des tests d'intégration end-to-end backend et des fixtures de seed démo.

## Critères d'acceptation

### Fixtures de démo (`backend/seeders/orchestrator.py` → `_seed_demo_epic5`)
- [x] Créer un exercice 2025 (01/01/2025 – 31/12/2025) avec 12 périodes mensuelles toutes closes
- [x] Écritures analytiques réparties sur toute l'année (charges 6xx, produits 7xx, axes CC-IT/CC-MKT/PRJ-ALPHA)
- [x] Un budget 2025 avec lignes (budget annuel — la ventilation mensuelle est calculée par l'API budget-réel)
- [x] Une facture EMISE à date d'échéance dépassée (pour test relance)
- [x] Un avoir BROUILLON lié à une facture existante

### Tests d'intégration `backend/tests/test_epic5_integration.py`

- [x] **Cycle clôture complet** :
  - Créer exercice → vérifier preview → clôturer → vérifier statut CLOS
  - Vérifier les écritures générées (journal CLOTURE + journal AN)
  - Tenter de créer une écriture sur l'exercice clos → HTTP 400

- [x] **Rapports analytiques cohérents** :
  - P&L : total_charges + resultat_net = total_produits (si bénéfice)
  - Balance : total_debit == total_credit (équilibre garanti)
  - Budget vs réel : cumul realise = Σ des réalisés mensuels

- [x] **Export fonctionnel** :
  - Export XLSX P&L → vérifier content-type et que le fichier n'est pas vide
  - Export CSV écritures → vérifier encoding UTF-8 BOM et séparateur `;`

- [x] **Avoirs** :
  - Créer avoir → émettre → vérifier écriture GL générée
  - Tenter de dépasser le montant de la facture d'origine → HTTP 422
  - PDF avoir → vérifier content-type `application/pdf`

- [x] **Relances** :
  - Facture en retard détectée correctement (jours_retard calculé)
  - Envoi relance (mock SMTP) → RelanceClient créé avec statut ENVOYEE
  - Échec SMTP → RelanceClient créé avec statut ECHEC
  - Historique tiers : relances triées par date desc

### Couverture globale
- [x] `pytest --tb=short` : 0 erreur (262 passed — warnings restants issus de libs tierces jose/pytest-asyncio, hors périmètre)
- [x] Aucune régression sur les tests des Epics 1–4 (suite complète)

> **Bugs corrigés découverts par ces tests :**
> - `cloture_service.py` et `router_rapports_analytiques.py` référençaient `CompteGeneral.code` (attribut inexistant — c'est `numero`)
> - Écriture de résultat `CLOT-{annee}-RESULTAT` déséquilibrée : contrepartie 120000/129000 inversée (bénéfice désormais crédité)

## Definition of Done

- Suite pytest verte, couverture Epic 5 complète
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/tests/test_epic5_integration.py` (nouveau)
- `backend/seed.py` ou `backend/demo_data_epic5.py` (ajout données démo)
- `backend/conftest.py` (ajout fixtures si nécessaire)
