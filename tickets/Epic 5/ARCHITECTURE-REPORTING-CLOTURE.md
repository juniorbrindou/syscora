# Architecture — Reporting analytique avancé & Clôture d'exercice (Epic 5 v5.0.0)

## Objectif

Compléter le cycle comptable par une **clôture d'exercice automatisée** (écritures de résultat, report à nouveau, verrouillage définitif) et enrichir la couche analytique par des **rapports de gestion avancés** (P&L par axe/section, balance segmentée, comparaison multi-périodes, exports Excel). Ajouter les **avoirs** et **relances clients** pour clore le cycle de facturation.

---

## Nouveaux modèles de données

### ExerciceComptable

```python
class ExerciceComptable(Base):
    __tablename__ = "exercices_comptables"

    id: int
    tenant_id: str
    annee: int                          # ex. 2025
    date_debut: date                    # 01/01/AAAA
    date_fin: date                      # 31/12/AAAA
    statut: ExerciceStatut              # OUVERT | EN_COURS_CLOTURE | CLOS
    date_cloture: datetime | None
    clos_par_id: int | None             # FK users
    resultat_net: Decimal | None        # calculé à la clôture
    ecritures_resultat_generees: bool   # False par défaut
    report_a_nouveau_genere: bool       # False par défaut
    created_at: datetime
    updated_at: datetime
```

### EcritureClôture

Écritures générées automatiquement lors de la clôture (résultat + report à nouveau). Stockées dans `EcritureGrandLivre` avec un journal dédié `CLOTURE`.

### Avoir

```python
class Avoir(Base):
    __tablename__ = "avoirs"

    id: int
    tenant_id: str
    numero_avoir: str                   # AV-YYYYMMDD-NNNNN
    facture_origine_id: int             # FK factures (obligatoire)
    tiers_id: int                       # FK tiers (dénormalisé)
    date_avoir: date
    motif: str
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal
    statut: AvoirStatut                 # BROUILLON | EMIS | ANNULE
    created_at: datetime
    updated_at: datetime
    lignes: list[LigneAvoir]
```

### LigneAvoir

```python
class LigneAvoir(Base):
    __tablename__ = "lignes_avoir"

    id: int
    avoir_id: int
    description: str
    quantite: Decimal
    prix_unitaire: Decimal
    taux_tva_id: int | None
    montant_ht: Decimal
    montant_tva: Decimal
```

### RelanceClient

```python
class RelanceClient(Base):
    __tablename__ = "relances_clients"

    id: int
    tenant_id: str
    tiers_id: int                       # FK tiers
    facture_id: int                     # FK factures
    date_relance: datetime
    niveau: int                         # 1 = amiable, 2 = formelle, 3 = contentieux
    canal: RelanceCanal                 # EMAIL | MANUEL
    statut: RelanceStatut               # ENVOYEE | ECHEC | IGNOREE
    email_destinataire: str | None
    objet_email: str | None
    created_by_id: int
    created_at: datetime
```

---

## Enums

```python
class ExerciceStatut(str, Enum):
    OUVERT = "OUVERT"
    EN_COURS_CLOTURE = "EN_COURS_CLOTURE"
    CLOS = "CLOS"

class AvoirStatut(str, Enum):
    BROUILLON = "BROUILLON"
    EMIS = "EMIS"
    ANNULE = "ANNULE"

class RelanceCanal(str, Enum):
    EMAIL = "EMAIL"
    MANUEL = "MANUEL"

class RelanceStatut(str, Enum):
    ENVOYEE = "ENVOYEE"
    ECHEC = "ECHEC"
    IGNOREE = "IGNOREE"
```

---

## Schéma de la clôture d'exercice

```
1. Vérifications préalables
   ├── Toutes les périodes de l'exercice sont CLOSES
   ├── Aucune écriture en brouillon sur l'exercice
   └── Exercice au statut OUVERT (pas déjà clos)

2. Calcul du résultat net
   ├── Σ soldes comptes de PRODUITS (classe 7xx)
   └── Σ soldes comptes de CHARGES (classe 6xx)
   → résultat_net = total_produits - total_charges

3. Génération écritures résultat (journal CLOTURE)
   ├── Solde chaque compte 6xx/7xx → compte 120 (Résultat exercice)
   └── EcritureGrandLivre + LignesEcriture créées, verrouillées

4. Génération report à nouveau (journal AN)
   ├── Reprendre soldes comptes de BILAN (1xx–5xx sauf 12x)
   └── Écritures d'ouverture sur N+1

5. Verrouillage
   ├── ExerciceComptable.statut → CLOS
   ├── Toutes PeriodeComptable de l'exercice → immuables
   └── Aucune nouvelle écriture possible sur l'exercice

6. Audit
   └── AuditLog CREATE exercice_cloture
```

---

## Rapports analytiques — logique SQL

### P&L par axe/section

```sql
SELECT
    a.code AS axe_code,
    a.nom AS axe_nom,
    s.code AS section_code,
    s.nom AS section_nom,
    c.code AS compte_code,
    c.nom AS compte_nom,
    c.type AS compte_type,       -- CHARGE | PRODUIT
    SUM(CASE WHEN e.sens='DEBIT' THEN e.montant ELSE 0 END) AS total_debit,
    SUM(CASE WHEN e.sens='CREDIT' THEN e.montant ELSE 0 END) AS total_credit,
    SUM(CASE WHEN c.type='CHARGE' AND e.sens='DEBIT' THEN e.montant
             WHEN c.type='CHARGE' AND e.sens='CREDIT' THEN -e.montant
             ELSE 0 END) AS charges,
    SUM(CASE WHEN c.type='PRODUIT' AND e.sens='CREDIT' THEN e.montant
             WHEN c.type='PRODUIT' AND e.sens='DEBIT' THEN -e.montant
             ELSE 0 END) AS produits
FROM ecritures_analytiques e
JOIN comptes_analytiques c ON e.compte_id = c.id
JOIN axes_analytiques a ON e.axe_id = a.id
LEFT JOIN sections_analytiques s ON e.section_id = s.id
WHERE e.tenant_id = :tenant_id
  AND e.date_ecriture BETWEEN :date_debut AND :date_fin
GROUP BY a.id, s.id, c.id
ORDER BY a.code, s.code, c.code
```

### Balance analytique segmentée

Agrégation par compte_analytique avec regroupement optionnel par axe ou section.

### Comparaison budget vs réel multi-périodes

```sql
-- Réel par mois
SELECT
    DATE_TRUNC('month', e.date_ecriture) AS mois,
    c.code, c.nom,
    SUM(...) AS realise
FROM ecritures_analytiques e ...
GROUP BY mois, c.id

-- Budget par mois (LigneBudget a déjà une période)
SELECT lb.periode, lb.compte_id, lb.montant_prevu
FROM lignes_budget lb
JOIN budgets b ON lb.budget_id = b.id
WHERE b.exercice = :annee ...
```

---

## Exports Excel — librairie openpyxl

Format de sortie :
- Un fichier `.xlsx` par rapport
- Feuille 1 : données tabulaires (en-têtes + lignes)
- Feuille 2 (si applicable) : synthèse / totaux
- Nom de fichier : `syscora-{rapport}-{date}.xlsx`
- Endpoint : `GET /api/{ressource}/export?format=xlsx|csv`

---

## Nouveaux endpoints API

| Méthode | Endpoint | Description |
|---|---|---|
| GET | `/api/exercices` | Liste exercices (filtres : annee, statut) |
| POST | `/api/exercices` | Créer un exercice |
| GET | `/api/exercices/{id}` | Détail exercice |
| POST | `/api/exercices/{id}/cloture` | Lancer la clôture |
| GET | `/api/exercices/{id}/preview-cloture` | Simulation résultat |
| POST | `/api/exercices/{id}/annuler-cloture` | Annuler EN_COURS_CLOTURE |
| GET | `/api/rapports/analytique/pnl` | P&L par axe/section |
| GET | `/api/rapports/analytique/balance` | Balance analytique |
| GET | `/api/rapports/analytique/budget-reel` | Budget vs réel multi-périodes |
| GET | `/api/rapports/analytique/pnl/export` | Export Excel P&L |
| GET | `/api/rapports/analytique/balance/export` | Export Excel balance |
| GET | `/api/ecritures/export` | Export CSV/Excel écritures |
| GET | `/api/factures/export` | Export CSV/Excel factures |
| POST | `/api/avoirs` | Créer un avoir |
| GET | `/api/avoirs` | Liste avoirs |
| GET | `/api/avoirs/{id}` | Détail avoir |
| POST | `/api/avoirs/{id}/emettre` | Émettre un avoir |
| GET | `/api/avoirs/{id}/pdf` | PDF avoir |
| POST | `/api/relances` | Créer/envoyer une relance |
| GET | `/api/relances` | Liste relances (filtres : tiers, facture) |
| GET | `/api/tiers/{id}/relances` | Historique relances par tiers |

---

## Permissions

| Action | Permission |
|---|---|
| Lire exercices | `exercice.read` |
| Créer/modifier exercice | `exercice.write` |
| Lancer clôture | `exercice.cloture` (admin/comptable) |
| Lire rapports analytiques | `analytique.read` |
| Exporter données | `export.read` |
| Créer avoirs | `facturation.write` |
| Émettre avoirs | `facturation.write` |
| Envoyer relances | `facturation.write` |

---

## Dépendances Epic 4 → Epic 5

| Ticket Epic 5 | Base existante |
|---|---|
| 119–121 | `PeriodeComptable`, `EcritureGrandLivre`, `Journal` (Epic 1) |
| 122–124 | `EcritureAnalytique`, `RepartitionAnalytique` (Epics 2–4) |
| 125 | Tous les routers existants (GET endpoints) |
| 126–127 | `Facture`, `LigneFacture`, `Tiers`, `email_service` (Epics 1–2) |
| 128–135 | Tous les services backend ci-dessus |
| 136–137 | Pattern tests 087 (isolation), 088 (E2E), 113–114 (pytest+Playwright) |
