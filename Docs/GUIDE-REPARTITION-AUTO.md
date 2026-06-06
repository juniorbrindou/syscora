# Guide — Répartition analytique automatique (v4.0.0)

Ce guide décrit l'utilisation des **règles de répartition automatique** introduites dans l'Epic 4.

## Vue d'ensemble

La répartition automatique permet de ventiler en lot des écritures analytiques (charges classe 6 par défaut) selon des clés prédéfinies, sans saisie manuelle écriture par écriture.

**Parcours utilisateur :**

1. Créer ou modifier une règle (`/regles-repartition`)
2. **Simuler** pour prévisualiser les écritures impactées
3. **Exécuter** pour créer les répartitions analytiques en base
4. Consulter l'**historique** des exécutions

## Types de clés (v4.0.0)

| Type | Description |
|---|---|
| **FIXE** | Pourcentages fixes par axe/section — la somme doit être **100 %** |
| **PROPORTIONNEL_SECTION** | Répartition au prorata des poids définis par section |

## Paramètres d'une règle

- **Libellé** : nom affiché dans la liste
- **Préfixe compte** : filtre sur le code compte (ex. `6` pour les charges)
- **Axe cible** (optionnel) : limite aux écritures rattachées à cet axe
- **Lignes** : axe, section optionnelle, pourcentage ou poids selon le type
- **Actif / inactif** : seules les règles actives sont proposées à l'exécution

## Simulation vs exécution

| Action | Effet |
|---|---|
| **Simulation** | Calcule la preview sans persister de `RepartitionAnalytique` |
| **Exécution** | Crée les répartitions et enregistre une entrée d'historique |

### Comportements automatiques

- Écriture **déjà répartie** → ignorée (warning)
- Écriture sur **période clôturée** → erreur HTTP 400
- Arrondi des montants ventilés ajusté sur la dernière ligne

## Données de démonstration

Avec `SEED_DEMO_DATA=true` (E2E / tenant demo), une règle **« Frais généraux IT/MKT 70-30 »** est créée automatiquement, ventilant 70 % vers l'axe IT et 30 % vers Marketing.

## Permissions

| Action | Permission |
|---|---|
| Lecture (liste, historique) | `analytique.read` |
| Création, simulation, exécution | `analytique.write` |

Les administrateurs disposent de tous les droits.

## API (référence rapide)

```
GET/POST   /api/regles-repartition
GET/PUT/DELETE /api/regles-repartition/{id}
POST       /api/regles-repartition/{id}/duplicate
POST       /api/regles-repartition/{id}/simuler
POST       /api/regles-repartition/{id}/executer
GET        /api/regles-repartition/{id}/executions
GET        /api/executions-repartition/{execution_id}
```

Corps optionnel simulation/exécution :

```json
{
  "date_debut": "2026-01-01T00:00:00",
  "date_fin": "2026-12-31T23:59:59"
}
```

## Architecture technique

Voir [tickets/Epic 4/ARCHITECTURE-REPARTITION-AUTO.md](../tickets/Epic%204/ARCHITECTURE-REPARTITION-AUTO.md) pour le modèle de données, le moteur de calcul et les décisions produit.
