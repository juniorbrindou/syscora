# TICKET-163 — Pièces jointes — modèle, stockage fichiers + API upload/download

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Backend pièces jointes |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / GED |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 159 |

## Contexte

Aucun justificatif ne peut être attaché aux factures ni aux écritures : trou de conformité comptable majeur (toute écriture doit être justifiable). Le projet de référence a `AccountingAttachment`/`AccountingDocument`. Le pattern d'upload existe déjà pour le logo société (avec atomicité fichier+DB depuis TICKET-145).

## Objectif

Créer le modèle `PieceJointe` polymorphe, la migration `0016_pieces_jointes`, le stockage disque et l'API upload/download/delete sécurisée.

## Modèle de données

```python
class EntitePieceJointe(str, enum.Enum):
    FACTURE = "FACTURE"
    ECRITURE_GL = "ECRITURE_GL"
    DEVIS = "DEVIS"
    AVOIR = "AVOIR"

class PieceJointe(Base):
    __tablename__ = "pieces_jointes"

    id = Column(Integer, primary_key=True, index=True)
    entite_type = Column(SQLEnum(EntitePieceJointe), nullable=False)
    entite_id = Column(Integer, nullable=False)
    nom_fichier = Column(String(255), nullable=False)        # nom original affiché
    nom_stockage = Column(String(64), unique=True, nullable=False)  # uuid4.hex + extension
    mime_type = Column(String(100), nullable=False)
    taille_octets = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    # index composite (entite_type, entite_id)
```

## Stockage & sécurité

- Répertoire `backend/uploads/pieces_jointes/` (monté en volume Docker, ajouté au backup)
- Nom de stockage = `uuid4().hex` + extension validée → **aucun nom client sur le disque** (anti path traversal)
- Extensions autorisées : `pdf, png, jpg, jpeg, xlsx, xls, csv, txt` ; taille max **10 Mo** (413 au-delà)
- Vérification du type MIME réel (magic bytes) cohérent avec l'extension — sinon 422
- Download : `Content-Disposition: attachment` avec le nom original assaini, jamais d'exécution inline
- Permission requise = permission **read/write du parent** (ex. `FACTURES_READ` pour télécharger une PJ de facture, `FACTURES_WRITE` pour uploader)
- Atomicité : écriture fichier puis commit DB ; si le commit échoue → fichier supprimé (pattern TICKET-145) ; à la suppression : commit DB puis unlink

## API

| Route | Description |
|---|---|
| `POST /api/pieces-jointes/{entite_type}/{entite_id}` | Upload multipart — vérifie l'existence du parent |
| `GET /api/pieces-jointes/{entite_type}/{entite_id}` | Liste des PJ du parent |
| `GET /api/pieces-jointes/{id}/download` | Téléchargement (FileResponse) |
| `DELETE /api/pieces-jointes/{id}` | Suppression fichier + ligne |

## Critères d'acceptation

- [ ] Migration `0016_pieces_jointes` avec index `(entite_type, entite_id)` upgrade/downgrade OK
- [ ] Upload refuse : extension interdite (422), > 10 Mo (413), parent inexistant (404), MIME incohérent (422) — messages français
- [ ] Aucune possibilité de path traversal (tests avec `../../etc/passwd` comme nom de fichier)
- [ ] Atomicité fichier+DB dans les deux sens vérifiée
- [ ] `docker-compose.yml` : volume `uploads_data` monté sur `api`, inclus dans la stratégie de backup (`Docs/BACKUP-RESTORE.md` mis à jour)
- [ ] Audit : actions `UPLOAD_PJ` / `DELETE_PJ` tracées

## Definition of Done

- Upload + download + delete fonctionnels sur les 4 types d'entités via Swagger

## Fichiers impactés

- `backend/models.py`
- `backend/schemas.py`
- `backend/messages.py`
- `backend/migrations/versions/0016_pieces_jointes.py` (créer)
- `backend/piece_jointe_service.py` (créer)
- `backend/routers/facturation/pieces_jointes.py` (créer)
- `backend/router_pieces_jointes.py` (shim, créer)
- `backend/main.py`
- `docker-compose.yml`
- `Docs/BACKUP-RESTORE.md`
