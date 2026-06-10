# TICKET-125 — Service + API export Excel/CSV (openpyxl)

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 4 — Backend exports |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Backend / Service |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 122, 123, 124 |

## Contexte

Les rapports analytiques (tickets 122, 123, 124) retournent du JSON. Les comptables ont besoin d'exporter ces données en Excel pour traitement externe ou archivage. Un service d'export générique évite la duplication de logique dans chaque router.

## Objectif

Créer `backend/export_service.py` (openpyxl) et brancher des endpoints d'export sur les rapports analytiques et les données brutes (écritures, factures).

## Critères d'acceptation

- [x] Ajout de `openpyxl` dans `backend/requirements.txt`

- [x] Fichier `backend/export_service.py` avec les fonctions :

### `export_to_xlsx(titre, colonnes, lignes) → BytesIO`
- Crée un workbook openpyxl
- Feuille 1 : en-tête en gras (row 1) + données (row 2+)
- Largeur colonnes auto-ajustée (max 50 chars)
- Ligne de total si la dernière ligne est fournie comme `totaux`
- Retourne un `BytesIO` prêt à streamer

### `export_to_csv(colonnes, lignes) → str`
- Encoding UTF-8 avec BOM (`﻿`) pour compatibilité Excel Windows
- Séparateur `;` (standard français)
- Retourne le contenu CSV en string

### `make_xlsx_response(bytesio, filename) → StreamingResponse`
- Content-Type : `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`
- Content-Disposition : `attachment; filename="{filename}"`

### `make_csv_response(content, filename) → Response`
- Content-Type : `text/csv; charset=utf-8-sig`

- [x] Endpoints d'export ajoutés :

| Endpoint | Description | Formats |
|---|---|---|
| `GET /api/rapports/analytique/pnl/export` | P&L analytique | xlsx, csv |
| `GET /api/rapports/analytique/balance/export` | Balance analytique | xlsx, csv |
| `GET /api/rapports/analytique/budget-reel/export` | Budget vs réel | xlsx |
| `GET /api/ecritures/export` | Écritures analytiques filtrées | xlsx, csv |
| `GET /api/factures/export` | Liste factures filtrée | xlsx, csv |

- [x] Paramètre `format` (query param) : `xlsx` (défaut) ou `csv`
- [x] Paramètre `date_debut` et `date_fin` repris identiques aux endpoints de rapport
- [x] Nom de fichier généré : `syscora-{rapport}-{YYYY-MM-DD}.{ext}` (date du jour)
- [x] Permission : `export.read` (attribuée par défaut aux rôles comptable, manager, admin)
- [x] Tests : générer un fichier xlsx et vérifier structure (colonnes, nb lignes, totaux)

## Definition of Done

- Exports fonctionnels, fichiers ouvrent correctement dans Excel
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/export_service.py` (nouveau)
- `backend/requirements.txt`
- `backend/router_rapports.py` ou `backend/router_rapports_analytiques.py`
- `backend/router_ecritures.py`
- `backend/router_facturation.py`
- `backend/tests/test_export_service.py` (nouveau)
