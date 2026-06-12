# TICKET-159 — Devis — modèle DB + API CRUD + workflow statuts

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Backend devis |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Facturation |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 158 |

## Contexte

Le cycle de vente commence au devis : sans lui, les utilisateurs gèrent leurs propositions commerciales hors outil puis ressaisissent tout en facture. Le projet de référence a `Quote`/`QuoteItem` avec workflow complet.

## Objectif

Créer les modèles `Devis`/`LigneDevis`, la migration `0014_devis`, l'API CRUD et la machine à états.

## Modèle de données

```python
class DevisStatut(str, enum.Enum):
    BROUILLON = "BROUILLON"
    ENVOYE = "ENVOYE"
    ACCEPTE = "ACCEPTE"
    REFUSE = "REFUSE"
    EXPIRE = "EXPIRE"
    CONVERTI = "CONVERTI"

class Devis(Base):
    __tablename__ = "devis"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(30), unique=True, index=True, nullable=False)  # DEV-YYYYMMDD-NNNNN
    statut = Column(SQLEnum(DevisStatut), nullable=False, default=DevisStatut.BROUILLON)
    tiers_id = Column(Integer, ForeignKey("tiers.id"), nullable=False)
    date_devis = Column(DateTime(timezone=True), nullable=False)
    date_validite = Column(DateTime(timezone=True), nullable=False)
    notes = Column(Text, nullable=True)
    total_ht = Column(Numeric(15, 2), default=0, nullable=False)
    total_tva = Column(Numeric(15, 2), default=0, nullable=False)
    total_ttc = Column(Numeric(15, 2), default=0, nullable=False)
    facture_id = Column(Integer, ForeignKey("factures.id"), nullable=True)  # posé à la conversion
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
```

`LigneDevis` : calquée sur `LigneFacture` (designation, quantite, prix_unitaire_ht, montants, taux_tva_id) + `article_id` FK nullable vers `articles`.

## Machine à états

```
BROUILLON ──envoyer──▶ ENVOYE ──accepter──▶ ACCEPTE ──convertir (160)──▶ CONVERTI
    │                    │ ──refuser──▶ REFUSE
    │                    └─(date_validite dépassée)─▶ EXPIRE (calculé à la lecture)
    └── modifiable / supprimable uniquement en BROUILLON
```

## API

| Route | Permission | Description |
|---|---|---|
| `GET /api/devis` | `DEVIS_READ` | Liste paginée, filtres `statut`, `tiers_id`, `q` (numéro) |
| `GET /api/devis/{id}` | `DEVIS_READ` | Détail avec lignes |
| `POST /api/devis` | `DEVIS_WRITE` | Création BROUILLON, numéro auto `DEV-YYYYMMDD-NNNNN` (pattern références écritures) |
| `PUT /api/devis/{id}` | `DEVIS_WRITE` | Modification — 422 si statut ≠ BROUILLON |
| `DELETE /api/devis/{id}` | `DEVIS_DELETE` | Suppression — 422 si statut ≠ BROUILLON |
| `POST /api/devis/{id}/envoyer` | `DEVIS_WRITE` | BROUILLON → ENVOYE |
| `POST /api/devis/{id}/accepter` | `DEVIS_WRITE` | ENVOYE → ACCEPTE |
| `POST /api/devis/{id}/refuser` | `DEVIS_WRITE` | ENVOYE → REFUSE |

## Critères d'acceptation

- [ ] Migration `0014_devis` upgrade/downgrade fonctionnelle (tables `devis` + `lignes_devis`)
- [ ] Permissions `DEVIS_READ/WRITE/DELETE` + matrice rôles
- [ ] Totaux recalculés côté serveur depuis les lignes (jamais confiance au client)
- [ ] Transition invalide → HTTP 422 avec message français explicite (« Seul un devis ENVOYÉ peut être accepté », etc.)
- [ ] Statut EXPIRE dérivé : un devis ENVOYE dont `date_validite < now` est retourné EXPIRE par l'API (sans job batch)
- [ ] `date_validite > date_devis` validé à la création/modification
- [ ] Numérotation séquentielle par jour, sans trou en cas de rollback non géré silencieusement
- [ ] Réponses `ApiResponse[T]` / `PaginatedResponse[T]`, messages centralisés dans `messages.py`

## Definition of Done

- Workflow complet testable via Swagger, toutes transitions et refus vérifiés

## Fichiers impactés

- `backend/models.py`
- `backend/schemas.py`
- `backend/permissions.py`
- `backend/messages.py`
- `backend/migrations/versions/0014_devis.py` (créer)
- `backend/routers/facturation/devis.py` (créer)
- `backend/router_devis.py` (shim compatibilité, créer)
- `backend/main.py`
