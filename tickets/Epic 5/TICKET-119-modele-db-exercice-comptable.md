# TICKET-119 — Modèle DB ExerciceComptable + entités clôture

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 2 — Backend clôture |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Backend / BDD |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-09 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-09 |
| **Dépendances** | 117 |

## Contexte

La gestion des exercices comptables (année fiscale) n'existe pas encore. La clôture d'exercice nécessite un modèle dédié `ExerciceComptable` pour orchestrer l'ensemble du processus (génération écritures résultat, report à nouveau, verrouillage).

## Objectif

Créer les modèles SQLAlchemy, les schémas Pydantic et la migration Alembic pour `ExerciceComptable`, `Avoir`, `LigneAvoir` et `RelanceClient`.

## Critères d'acceptation

- [x] `backend/models.py` : ajout de 4 nouvelles classes ORM :
  - `ExerciceComptable` (champs : id, tenant_id, annee, date_debut, date_fin, statut, date_cloture, clos_par_id FK users, resultat_net, ecritures_resultat_generees, report_a_nouveau_genere, created_at, updated_at)
  - `Avoir` (champs : id, tenant_id, numero_avoir, facture_origine_id FK factures, tiers_id FK tiers, date_avoir, motif, montant_ht, montant_tva, montant_ttc, statut, created_at, updated_at + relation `lignes`)
  - `LigneAvoir` (champs : id, avoir_id FK, description, quantite, prix_unitaire, taux_tva_id FK nullable, montant_ht, montant_tva)
  - `RelanceClient` (champs : id, tenant_id, tiers_id FK, facture_id FK, date_relance, niveau int, canal, statut, email_destinataire, objet_email, created_by_id FK users, created_at)
- [x] Enums ajoutés dans `models.py` ou fichier `enums.py` dédié :
  - `ExerciceStatut` : OUVERT, EN_COURS_CLOTURE, CLOS
  - `AvoirStatut` : BROUILLON, EMIS, ANNULE
  - `RelanceCanal` : EMAIL, MANUEL
  - `RelanceStatut` : ENVOYEE, ECHEC, IGNOREE
- [x] `backend/schemas.py` : DTOs Pydantic pour chaque modèle :
  - `ExerciceComptableCreate`, `ExerciceComptableRead`, `ExerciceComptableUpdate`
  - `AvoirCreate`, `AvoirRead`, `LigneAvoirCreate`, `LigneAvoirRead`
  - `RelanceClientCreate`, `RelanceClientRead`
  - `PreviewClotureResponse` (resultat_net, nb_ecritures_charges, nb_ecritures_produits, total_charges, total_produits, warnings: list[str])
- [x] Migration Alembic générée et applicable :
  - `alembic revision --autogenerate -m "TICKET-119 exercice_comptable_avoir_relance"`
  - `alembic upgrade head` sans erreur
- [x] Contraintes d'intégrité :
  - `ExerciceComptable` : unicité `(tenant_id, annee)`
  - `Avoir` : `facture_origine_id` NOT NULL
  - `RelanceClient` : index sur `(tenant_id, tiers_id)` et `(tenant_id, facture_id)`
- [x] `pytest` backend passe (0 régression)

## Definition of Done

- Migration appliquée sans erreur
- Tests existants verts
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/models.py`
- `backend/schemas.py`
- `backend/migrations/versions/0012_exercice_avoir_relance.py` (nouveau)
