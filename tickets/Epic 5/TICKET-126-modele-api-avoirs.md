# TICKET-126 — Modèle + API avoirs (crédit notes)

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 5 — Backend avoirs |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Backend / API |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 119 |

## Contexte

Actuellement, une facture émise peut être "annulée" mais il n'existe pas de mécanisme d'avoir (crédit note) : document comptable qui annule partiellement ou totalement une facture émise, génère une écriture inverse, et peut être imprimé/envoyé au client. L'avoir est indispensable pour gérer les retours, remises a posteriori et erreurs de facturation.

## Objectif

Créer `backend/router_avoirs.py` avec CRUD complet, émission, et génération PDF.

## Critères d'acceptation

- [x] Fichier `backend/router_avoirs.py` avec les endpoints suivants, préfixés `/api/avoirs` :

| Méthode | Chemin | Description |
|---|---|---|
| GET | `/` | Liste avoirs (filtres : tiers_id, statut, date_debut, date_fin) + pagination |
| POST | `/` | Créer un avoir lié à une facture |
| GET | `/{id}` | Détail avoir + lignes |
| PUT | `/{id}` | Modifier (uniquement si statut BROUILLON) |
| DELETE | `/{id}` | Supprimer (uniquement si statut BROUILLON) |
| POST | `/{id}/emettre` | Émettre l'avoir (BROUILLON → EMIS) |
| POST | `/{id}/annuler` | Annuler un avoir EMIS |
| GET | `/{id}/pdf` | Générer PDF de l'avoir |
| GET | `/facture/{facture_id}` | Liste des avoirs liés à une facture |

- [x] Logique métier `POST /` :
  - `facture_origine_id` requis ; facture doit exister et appartenir au tenant
  - La facture doit être au statut EMISE ou PAYEE (pas BROUILLON ni ANNULEE)
  - `numero_avoir` auto-généré : `AV-YYYYMMDD-NNNNN` (même séquence que les références écritures)
  - `tiers_id` dénormalisé depuis la facture d'origine
  - `statut` initial : BROUILLON

- [x] Logique métier `POST /{id}/emettre` :
  - Vérifier que `montant_ttc > 0`
  - Vérifier que toutes les lignes ont `montant_ht > 0`
  - Passer statut BROUILLON → EMIS
  - Écriture GL inverse générée dans le journal de ventes/achats : débit compte tiers, crédit compte de produit (sens inverse de la facture d'origine)
  - AuditLog CREATE

- [x] `GET /{id}/pdf` :
  - Réutiliser `pdf_service.py` existant
  - En-tête : "AVOIR" bien visible, numéro avoir, date, référence facture d'origine
  - Corps : lignes avec description, qté, PU HT, taux TVA, montant HT
  - Pied de page : total HT, total TVA, total TTC
  - Mention légale : "Cet avoir annule et remplace partiellement/totalement la facture {numero}"

- [x] Règles de validation :
  - `montant_ttc` de l'avoir ne peut pas dépasser `montant_ttc` de la facture d'origine
  - Enregistrement dans `main.py`
- [x] `pytest` : créer, émettre, PDF, erreurs métier (facture inexistante, dépassement montant)

## Definition of Done

- Avoir créable, émissible, PDF généré
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/router_avoirs.py` (nouveau)
- `backend/pdf_service.py` (ajout fonction `generer_pdf_avoir`)
- `backend/main.py`
- `backend/tests/test_router_avoirs.py` (nouveau)
