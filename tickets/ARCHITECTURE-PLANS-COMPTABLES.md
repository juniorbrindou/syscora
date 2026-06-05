# Architecture — Plans comptables PCG & SYSCOHADA

Document de référence pour l’épic **031–036**.  
Complète la base existante (`PlanComptable`, `chart_of_accounts`, seeders dans `main.py`).

## État actuel (baseline)

| Élément | Existant | Limite |
|---|---|---|
| Enum `PlanComptable` | PCG, SYSCOHADA | Pas de version ni métadonnées |
| Tables | `classes_comptables`, `comptes_generaux` | Pas de hiérarchie parent/enfant |
| Plan actif | `global_settings.plan_comptable` | Global, pas lié à la société |
| Seed | ~50 comptes/plan dans `main.py` | Échantillon, pas chart officiel |
| Règles métier | Comptes `411000`/`401000` en dur | Casse si plan SYSCOHADA actif |

## Vision — montée en charge par paliers

```mermaid
flowchart TB
    subgraph L0["Niveau 0 — Registre"]
        R[ChartRegistry<br/>code, version, locale, format numéro]
    end
    subgraph L1["Niveau 1 — Classes"]
        C[ClasseComptable<br/>1–7 PCG / 1–8 SYSCOHADA]
    end
    subgraph L2["Niveau 2 — Rubriques"]
        G[RubriqueComptable<br/>groupes 60, 61, 62…]
    end
    subgraph L3["Niveau 3 — Comptes généraux"]
        CG[CompteGeneral<br/>collectif / imputable]
    end
    subgraph L4["Niveau 4 — Auxiliaires"]
        CA[CompteAuxiliaire ou sous-comptes tiers]
    end
    subgraph L5["Niveau 5 — Config métier"]
        CFG[PlanCompteConfig<br/>clients, TVA, banque, résultat…]
    end

    R --> C --> G --> CG --> CA
    R --> CFG
    CFG -.-> CG
```

### Niveau 0 — Registre des plans

Table `chart_of_accounts_registry` (ou enrichissement `GlobalSetting` structuré) :

| Champ | Exemple PCG | Exemple SYSCOHADA |
|---|---|---|
| `code` | PCG | SYSCOHADA |
| `version` | 2025-01 | 2017-revised |
| `locale` | fr-FR | fr-OHADA |
| `numero_pattern` | `^\d{6}$` | `^\d{1,4}$` |
| `seed_version` | 1 | 1 |
| `is_active` | true | true |

Permet : idempotence des seeders, migrations de données chart, affichage UI.

### Niveau 1 — Classes comptables

**Déjà en place.** Conserver `ClasseComptable` avec `chart_of_accounts`.

### Niveau 2 — Rubriques (optionnel V1, recommandé V2)

Nouvelle entité `RubriqueComptable` :

- `classe_id`, `numero` (ex. 60), `libelle`, `chart_of_accounts`
- Facilite navigation tree UI et imports FEC/CSV par bloc

**Palier V1** : rubriques dérivées du préfixe numéro (pas de table).  
**Palier V2** : table explicite + FK `CompteGeneral.rubrique_id`.

### Niveau 3 — Comptes généraux

Enrichissements proposés sur `CompteGeneral` :

| Colonne | Rôle |
|---|---|
| `parent_id` | Hiérarchie (411 → 411000 → 411001) |
| `niveau` | 1=classe synthèse, 2=rubrique, 3=compte, 4=sous-compte |
| `is_collectif` | Compte de regroupement (411 Clients) |
| `allow_manual_entry` | Saisie directe autorisée |
| `system_role` | Enum optionnel : CLIENT, FOURNISSEUR, BANQUE, TVA_COLLECTEE… |

Contrainte : unicité `(numero, chart_of_accounts)` — déjà en migration 0002.

### Niveau 4 — Comptes auxiliaires

Aujourd’hui : tiers → `compte_client_id` / auxiliaires auto (`411{tiers.id:04d}`).

**Cible** : auxiliaires rattachés au **collectif du plan actif** via `PlanCompteConfig`, pas de numéros PCG en dur.

### Niveau 5 — Configuration métier par plan

Table `plan_compte_config` (1 ligne par plan) :

```yaml
PCG:
  compte_clients_collectif: "411000"
  compte_fournisseurs_collectif: "401000"
  compte_banque_defaut: "512000"
  compte_caisse_defaut: "530000"
  compte_tva_collectee: "445700"
  compte_tva_deductible: "445660"
  compte_capital: "101000"
  compte_resultat: "120000"
SYSCOHADA:
  compte_clients_collectif: "411"
  compte_fournisseurs_collectif: "401"
  compte_banque_defaut: "521"
  compte_tva_collectee: "4431"
  compte_tva_deductible: "4451"
  # …
```

Consommée par : `facturation_comptable`, paiements, import bancaire, rapports.

## Architecture seeders

Extraire `main.py` vers un module dédié :

```
backend/
  seeders/
    __init__.py
    orchestrator.py       # seed_all(db), ordre, transactions
    base.py               # ChartSeeder ABC, idempotence par seed_version
    registry.py           # enregistrement PCG / SYSCOHADA
    plans/
      pcg/
        __init__.py
        metadata.yaml     # version, libellés classes
        comptes.yaml      # liste structurée (numero, libelle, type, classe, parent?)
      syscohada/
        __init__.py
        metadata.yaml
        comptes.yaml
```

### Principes

1. **Idempotence** : comparer `seed_version` registre vs fichiers ; skip ou upsert.
2. **Séparation données / code** : YAML versionné, pas de listes de 200 lignes dans Python.
3. **Ordre de seed** : registre → classes → rubriques (V2) → comptes → config métier → journaux/TVA plan-spécifiques.
4. **CLI** : `python -m seeders --plan PCG --force` pour réimport dev.
5. **Tests** : fixture charge YAML minimal ; assert comptes système présents par plan.

### Palier de complétude des charts

| Palier | PCG | SYSCOHADA | Usage |
|---|---|---|---|
| **MVP** (actuel) | ~45 comptes | ~55 comptes | Demo, dev |
| **V1** (ticket 033–034) | ~200 comptes usuels | ~180 comptes usuels | PME réelle |
| **V2** | Import ANC/FEC complet | Chart OHADA officiel | Production audit |

## Plan actif & société

**Aujourd’hui** : un seul plan global (`global_settings`).

**Cible escaladée** :

1. **Phase A** : garder global_settings (mono-société Syscora).
2. **Phase B** (TICKET-028+) : `Societe.plan_comptable` figé à la création ; écritures GL portent `chart_of_accounts` en snapshot.
3. **Phase C** (futur) : multi-société, un plan par société.

Règle : **aucune écriture ne référence un compte d’un autre plan** — validation au POST écriture.

Règle de bascule : `PUT /pcg/plan` retourne **HTTP 409** si des écritures GL existent déjà sur le plan courant.

## Dépendances avec tickets existants

| Ticket existant | Lien |
|---|---|
| 022 UI PCG | Consomme arborescence + recherche (palier L2/L3) |
| 028 Paramètres société | Plan comptable à l’onboarding |
| 008 Facture ↔ GL | Doit lire `PlanCompteConfig` |
| 023 FEC | Numérotation selon `numero_pattern` du plan |

## Ordre d’implémentation recommandé

```mermaid
flowchart LR
    T031[031 Modèle + registre]
    T032[032 Framework seeders]
    T033[033 Chart PCG V1]
    T034[034 Chart SYSCOHADA V1]
    T035[035 PlanCompteConfig]
    T036[036 Règles métier plan-aware]
    T022[022 UI existant]

    T031 --> T032 --> T033
    T032 --> T034
    T033 --> T035
    T034 --> T035
    T035 --> T036 --> T022
```
