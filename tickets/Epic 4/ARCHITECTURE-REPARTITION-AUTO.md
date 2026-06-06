# Architecture — Répartition analytique automatique (Epic 4 v4.0.0)

## Objectif

Automatiser la ventilation des **écritures analytiques** charges (frais généraux) vers plusieurs axes/sections via des **règles paramétrables**, avec **simulation** avant exécution et **piste d'audit**.

Réutilise le modèle existant `RepartitionAnalytique` / `RepartitionLigne` (Epic 2) — pas de nouvelles écritures GL en v4.0.

---

## Schéma entités

```
RegleRepartition
├── id, libelle, type_cle (FIXE | PROPORTIONNEL_SECTION)
├── axe_cible_id (FK axes) — axe de référence pour PROPORTIONNEL
├── compte_prefix (ex. "606") — filtre codes compte analytique
├── is_active, created_at, updated_at
└── lignes[] → RegleRepartitionLigne
        ├── axe_id, section_id (opt.)
        ├── pourcentage (FIXE, somme = 100)
        └── poids (PROPORTIONNEL_SECTION)

ExecutionRepartition
├── regle_id, mode (SIMULATION | EXECUTION)
├── date_debut, date_fin (filtre optionnel)
├── nb_cibles, nb_traitees, nb_ignorees, montant_total
├── executed_by (FK users), executed_at
├── warnings (JSON text)
└── lignes[] → ExecutionRepartitionLigne
        ├── ecriture_source_id, repartition_id (null si simulation)
        ├── montant_source, detail (JSON preview lignes)
```

---

## Flux d'exécution

```
1. Charger RegleRepartition + lignes
2. Sélectionner EcritureAnalytique sources :
   - compte.code.startswith(compte_prefix) si défini
   - pas de RepartitionAnalytique existante pour ecriture_id
   - date_ecriture dans [date_debut, date_fin] si fourni
   - aucune date en période comptable clôturée (sinon HTTP 400)
3. Pour chaque écriture :
   a. compute_lignes(regle, montant)
   b. apply_rounding → somme montants = montant écriture
4. SIMULATION → retour preview JSON, rien persisté (sauf log audit optionnel)
5. EXECUTION → transaction :
   - Créer RepartitionAnalytique + RepartitionLigne
   - Créer ExecutionRepartition + lignes
   - log_audit CREATE
```

---

## Types de clés v4.0

| Type | Description | Validation |
|---|---|---|
| **FIXE** | Pourcentages fixes par ligne | Σ pourcentages = 100 ± 0.01 |
| **PROPORTIONNEL_SECTION** | Répartition selon poids des sections | Σ poids > 0 ; sections actives de l'axe cible |

Hors scope v4.0 : clé effectifs, clé CA, écritures GL filles.

---

## Arrondi

Montant ligne = `round(montant × pct / 100, 2)`.  
Écart résiduel (centimes) imputé sur la **dernière ligne**.

---

## Permissions

| Action | Permission |
|---|---|
| Lire règles / historique | `analytique.read` |
| CRUD règles | `analytique.write` |
| Simuler / exécuter | `analytique.write` |

---

## Multi-tenant

Règles et exécutions dans la **DB tenant** (session `get_db` existante). Aucune table master.

---

## Fichiers implémentation

| Fichier | Rôle |
|---|---|
| `models.py` | Enums + ORM |
| `migrations/versions/0011_regles_repartition_auto.py` | Schéma PostgreSQL |
| `repartition_auto_service.py` | Moteur métier |
| `router_regles_repartition.py` | API REST |
| `seeders/orchestrator.py` | Règles demo |
| `tests/test_repartition_auto*.py` | Validation |

---

## API (préfixe `/api`)

| Méthode | Route |
|---|---|
| GET/POST | `/regles-repartition` |
| GET/PUT/DELETE | `/regles-repartition/{id}` |
| POST | `/regles-repartition/{id}/duplicate` |
| POST | `/regles-repartition/{id}/simuler` |
| POST | `/regles-repartition/{id}/executer` |
| GET | `/regles-repartition/{id}/executions` |
| GET | `/executions-repartition/{execution_id}` |
