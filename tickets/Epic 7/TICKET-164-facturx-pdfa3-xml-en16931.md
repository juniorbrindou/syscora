# TICKET-164 — Factur-X — génération PDF/A-3 + XML EN 16931

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Backend Factur-X |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Backend / E-invoicing |
| **Effort estimé** | L |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 156 |

## Contexte

Réforme française de la facturation électronique : réception obligatoire pour toutes les entreprises en **septembre 2026**, émission obligatoire pour les PME en **septembre 2027**. Le format pivot franco-allemand est **Factur-X** : un PDF/A-3 contenant un XML CII (Cross-Industry Invoice) conforme à la norme **EN 16931**. Sans ce format, Syscora devient inutilisable pour les entreprises françaises à très court terme.

## Objectif

Créer `facturx_service.py` qui transforme une facture émise en Factur-X (profil **EN 16931**), exposé via `GET /api/factures/{id}/facturx`.

## Conception

- Librairie : **`factur-x`** (Akretion) — embarque le XML dans le PDF et le convertit en PDF/A-3, valide contre les XSD officiels
- Génération XML CII depuis les données existantes :
  - **Vendeur** : `ParametresSociete` (nom, adresse, `siret`, `tva_intracom`) — déjà en base
  - **Acheteur** : `Tiers` (raison_sociale, adresse, siret, `tva_intracom` — **colonne à ajouter**)
  - **Lignes** : désignation, quantité, prix unitaire HT, montants
  - **TVA** : ventilation par taux (regroupement des lignes par `taux_tva`)
  - **Totaux** : HT / TVA / TTC, devise EUR, date d'échéance
- Migration `0017_facturx_champs_legaux` : `tiers.tva_intracom` (String(20), nullable) + `tiers.code_pays` (String(2), default "FR")
- Le PDF de base est celui de `generate_facture_pdf` existant ; le service y attache le XML puis convertit en PDF/A-3

## API

| Route | Permission | Règles |
|---|---|---|
| `GET /api/factures/{id}/facturx` | `FACTURES_READ` | Facture `type=VENTE` et statut `EMISE` ou `PAYEE` uniquement — sinon 422 |
| `GET /api/factures/{id}/facturx/verifier` | `FACTURES_READ` | Pré-contrôle : liste les champs légaux manquants (SIRET tiers, TVA intracom, adresse…) sans générer |

## Critères d'acceptation

- [ ] `factur-x` ajouté à `requirements.txt`, génération validée contre les XSD EN 16931 embarqués
- [ ] Migration `0017_facturx_champs_legaux` upgrade/downgrade OK ; `tva_intracom` exposé dans les schemas + formulaire tiers (UI en 170)
- [ ] Le endpoint `/verifier` retourne `{ conforme: bool, champs_manquants: [...] }` avec libellés français
- [ ] Génération refusée avec 422 et message explicite si des champs légaux manquent (le message liste les champs)
- [ ] Le fichier produit s'ouvre comme un PDF normal et le XML est extractible (test avec la lib elle-même en round-trip)
- [ ] Ventilation TVA exacte : somme des bases et montants par taux = totaux facture (centimes près, `Decimal`)
- [ ] Brouillon/annulée/achat → 422 ; messages dans `messages.py`
- [ ] Audit : action `EXPORT_FACTURX` tracée

## Definition of Done

- Round-trip vérifié : générer → relire le XML avec `factur-x` → mêmes totaux
- Un fichier exemple archivé dans `Docs/exemples/facture-facturx-exemple.pdf`

## Fichiers impactés

- `backend/facturx_service.py` (créer)
- `backend/models.py` (Tiers)
- `backend/schemas.py`
- `backend/messages.py`
- `backend/migrations/versions/0017_facturx_champs_legaux.py` (créer)
- `backend/routers/facturation/factures.py` (2 routes)
- `backend/requirements.txt`
- `Docs/exemples/` (créer)
