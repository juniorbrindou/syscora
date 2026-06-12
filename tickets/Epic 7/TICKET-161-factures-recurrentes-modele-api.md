# TICKET-161 — Factures récurrentes — modèle DB + API CRUD

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Backend récurrentes |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Facturation |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 158 |

## Contexte

Les abonnements et prestations récurrentes (loyers, maintenance, honoraires mensuels) obligent aujourd'hui à recréer la même facture chaque mois. Le projet de référence a `RecurringInvoice`/`RecurringInvoiceItem`.

## Objectif

Créer les modèles `FactureRecurrente`/`LigneFactureRecurrente`, la migration `0015_factures_recurrentes` et l'API CRUD. La génération automatique est traitée en 162.

## Modèle de données

```python
class PeriodiciteRecurrence(str, enum.Enum):
    MENSUELLE = "MENSUELLE"
    TRIMESTRIELLE = "TRIMESTRIELLE"
    SEMESTRIELLE = "SEMESTRIELLE"
    ANNUELLE = "ANNUELLE"

class FactureRecurrente(Base):
    __tablename__ = "factures_recurrentes"

    id = Column(Integer, primary_key=True, index=True)
    libelle = Column(String(200), nullable=False)
    tiers_id = Column(Integer, ForeignKey("tiers.id"), nullable=False)
    periodicite = Column(SQLEnum(PeriodiciteRecurrence), nullable=False)
    jour_emission = Column(Integer, nullable=False, default=1)        # 1–28
    date_debut = Column(DateTime(timezone=True), nullable=False)
    date_fin = Column(DateTime(timezone=True), nullable=True)         # null = sans fin
    prochaine_emission = Column(DateTime(timezone=True), nullable=False, index=True)
    echeance_jours = Column(Integer, nullable=False, default=30)      # date_echeance = émission + N jours
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    nb_factures_generees = Column(Integer, default=0, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
```

`LigneFactureRecurrente` : designation, quantite, prix_unitaire_ht, taux_tva_id, `article_id` FK nullable.
Ajout sur `Facture` : colonne `facture_recurrente_id` FK nullable (traçabilité des factures générées).

## API

| Route | Permission | Description |
|---|---|---|
| `GET /api/factures-recurrentes` | `FACTURES_READ` | Liste paginée, filtres `actif`, `tiers_id` |
| `GET /api/factures-recurrentes/{id}` | `FACTURES_READ` | Détail + lignes + liste des factures générées |
| `POST /api/factures-recurrentes` | `FACTURES_WRITE` | Création — calcule `prochaine_emission` initiale |
| `PUT /api/factures-recurrentes/{id}` | `FACTURES_WRITE` | Modification (lignes remplacées) |
| `POST /api/factures-recurrentes/{id}/toggle` | `FACTURES_WRITE` | Pause / reprise (`is_active`) |
| `DELETE /api/factures-recurrentes/{id}` | `FACTURES_DELETE` | Suppression — les factures déjà générées restent |
| `POST /api/factures-recurrentes/{id}/generer` | `FACTURES_WRITE` | Génération manuelle immédiate (réutilise le service de 162) |

## Critères d'acceptation

- [ ] Migration `0015_factures_recurrentes` (2 tables + colonne `factures.facture_recurrente_id`) upgrade/downgrade OK
- [ ] `jour_emission` borné 1–28 (évite les mois courts), validation Pydantic
- [ ] `date_fin` postérieure à `date_debut` si fournie ; modèle avec au moins 1 ligne
- [ ] Calcul `prochaine_emission` : première occurrence ≥ `date_debut` au `jour_emission` selon la périodicité
- [ ] Réponses `ApiResponse[T]` / `PaginatedResponse[T]`, messages français centralisés

## Definition of Done

- CRUD complet testable via Swagger, calcul de prochaine émission vérifié sur les 4 périodicités

## Fichiers impactés

- `backend/models.py`
- `backend/schemas.py`
- `backend/messages.py`
- `backend/migrations/versions/0015_factures_recurrentes.py` (créer)
- `backend/routers/facturation/recurrentes.py` (créer)
- `backend/router_factures_recurrentes.py` (shim, créer)
- `backend/main.py`
