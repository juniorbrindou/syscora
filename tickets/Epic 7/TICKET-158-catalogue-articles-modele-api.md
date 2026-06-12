# TICKET-158 — Catalogue articles — modèle DB + API CRUD

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Backend articles |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / Facturation |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 156 |

## Contexte

Chaque ligne de facture est aujourd'hui saisie manuellement (désignation, prix, TVA). Le projet de référence dispose d'un catalogue `Item` qui préremplit les lignes et fiabilise l'imputation comptable. Sans catalogue, impossible de construire les devis (159) et les factures récurrentes (161) proprement.

## Objectif

Créer le modèle `Article`, la migration `0013_articles`, les permissions et l'API CRUD `/api/articles`.

## Modèle de données

```python
class TypeArticle(str, enum.Enum):
    PRODUIT = "PRODUIT"
    SERVICE = "SERVICE"

class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), unique=True, index=True, nullable=False)
    designation = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(SQLEnum(TypeArticle), nullable=False, default=TypeArticle.SERVICE)
    prix_unitaire_ht = Column(Numeric(15, 4), nullable=False)
    taux_tva_id = Column(Integer, ForeignKey("taux_tva.id"), nullable=False)
    compte_produit_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=True)  # classe 7
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)
```

## API

| Route | Permission | Description |
|---|---|---|
| `GET /api/articles` | `ARTICLES_READ` | Liste paginée (`PaginatedResponse`), filtres `q` (code/désignation), `type`, `actif` |
| `GET /api/articles/{id}` | `ARTICLES_READ` | Détail |
| `POST /api/articles` | `ARTICLES_WRITE` | Création — 409 si code dupliqué (message français, pattern TICKET exercices) |
| `PUT /api/articles/{id}` | `ARTICLES_WRITE` | Modification |
| `DELETE /api/articles/{id}` | `ARTICLES_DELETE` | Désactivation logique (`is_active=False`) si référencé, suppression sinon |

## Critères d'acceptation

- [ ] Migration `0013_articles` upgrade/downgrade fonctionnelle
- [ ] Permissions `ARTICLES_READ/WRITE/DELETE` ajoutées à `permissions.py` + matrice rôles (admin : tout, comptable : read/write, manager : read)
- [ ] Schemas Pydantic `ArticleCreate`, `ArticleUpdate`, `ArticleRead` dans `schemas.py`
- [ ] Validation : `prix_unitaire_ht >= 0`, `taux_tva_id` existant et actif, `compte_produit_id` de classe 7 si fourni
- [ ] Code dupliqué → HTTP 409 avec message français lisible (jamais de code brut)
- [ ] Seed démo : 5 articles (prestations + produits) créés au démarrage
- [ ] Messages dans `messages.py` (`ErrorMsg`/`SuccessMsg`), réponses `ApiResponse[T]`

## Definition of Done

- API testable via Swagger, migration appliquée, seed visible en base
- Tests pytest basiques CRUD inclus (complétés en 171)

## Fichiers impactés

- `backend/models.py`
- `backend/schemas.py`
- `backend/permissions.py`
- `backend/messages.py`
- `backend/migrations/versions/0013_articles.py` (créer)
- `backend/routers/facturation/articles.py` (créer)
- `backend/router_articles.py` (shim compatibilité, créer)
- `backend/main.py` (include_router)
- `backend/admin_seed.py` (seed démo)
