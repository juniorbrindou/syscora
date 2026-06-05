# TICKET-005 — Import bancaire OFX et MT940

| Champ | Valeur |
|---|---|
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Trésorerie |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

L'import CSV est **déjà implémenté** (`POST /api/comptes-bancaires/{id}/import-csv` dans `router_tresorerie.py`). La roadmap §2g exige en plus les formats **OFX** (Open Financial Exchange, courant sur export banques en ligne) et **MT940** (SWIFT, relevés professionnels).

## Problème actuel

- Seul le CSV custom (`date_operation, date_valeur, libelle, montant, sens`) est supporté.
- Pas de parsing OFX (`STMTTRN`, `TRNAMT`, `DTPOSTED`, …).
- Pas de parsing MT940 (tags `:61:`, `:86:`, `:20:`, …).
- Les utilisateurs professionnels doivent convertir manuellement leurs relevés.

## Objectif

Ajouter deux endpoints d'import produisant des `TransactionBancaire` avec la **même sémantique** que l'import CSV (dédoublonnage, compteur imported/skipped/errors).

## Périmètre

### In scope

#### Routes

| Route | Format | Content-Type accepté |
|---|---|---|
| `POST /comptes-bancaires/{id}/import-ofx` | OFX 1.x / 2.x (SGML et XML) | `application/x-ofx`, `text/plain`, multipart file `.ofx` |
| `POST /comptes-bancaires/{id}/import-mt940` | MT940 SWIFT | `.940`, `.sta`, `.txt` |

#### Mapping vers `TransactionBancaire`

| Champ modèle | Source OFX | Source MT940 |
|---|---|---|
| `date_operation` | `DTPOSTED` / `DTUSER` | `:61:` (date comptable) |
| `date_valeur` | `DTAVAIL` si présent | `:61:` (date valeur) |
| `libelle` | `NAME` + `MEMO` | `:86:` |
| `montant` | `abs(TRNAMT)` | montant `:61:` |
| `sens` | signe `TRNAMT` | C/D dans `:61:` |
| `reference_banque` | `FITID` ou `CHECKNUM` | `:61:` ref + `:20:` |

#### Dédoublonnage

- Réutiliser la logique CSV : `(compte_bancaire_id, reference_banque)` unique.
- Générer ref synthétique `OFX-{fitid}` / `MT940-{hash ligne}` si absent.

#### Structure code

```
backend/
  import_bancaire/
    __init__.py
    csv_parser.py      # extraire logique existante router_tresorerie
    ofx_parser.py
    mt940_parser.py
    service.py         # import_transactions(db, compte_id, rows) -> stats
```

Refactoriser `import_csv` pour appeler `service.import_transactions`.

#### Tests

- Fixtures : `tests/fixtures/sample.ofx`, `tests/fixtures/sample.mt940` (anonymisés).
- Assert imported count, skip doublon, erreur format invalide → 400.

### Out of scope

- CAMT.053 (ISO 20022 XML) — ticket futur.
- Validation IBAN fichier vs compte bancaire (warning seulement en v2).
- Import automatique planifié (SFTP).

## Critères d'acceptation

- [x] Import OFX sample → N transactions en base, champs corrects.
- [x] Import MT940 sample → idem.
- [x] Second import même fichier → `skipped` = N, `imported` = 0.
- [x] Fichier corrompu → HTTP 400 + message lisible.
- [x] Permission `tresorerie.write` requise.
- [x] Réponse JSON identique au CSV : `{ imported, skipped, errors[] }`.
- [x] Tests pytest ≥ 6 cas (OFX ok, MT940 ok, doublon, malformed, compte inconnu 404).

## Tâches techniques

### OFX

- Parser minimal sans dépendance lourde si possible (regex + `xml.etree` pour OFX2).
- Alternative : dépendance `ofxparse` (évaluer licence + maintenance).

### MT940

- Parser ligne par ligne des tags SWIFT.
- Gérer multiligne `:86:`.
- Parser dates format `YYMMDD`.

### Refactor CSV

- Extraire boucle import de `router_tresorerie.py` vers `import_bancaire/service.py` sans régression tests existants.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/import_bancaire/` | **Nouveau package** |
| `backend/router_tresorerie.py` | Refactor + 2 routes |
| `backend/requirements.txt` | Optionnel (`ofxparse`) |
| `backend/tests/test_import_bancaire.py` | **Nouveau** |
| `backend/tests/fixtures/` | Fichiers sample |

## Dépendances

- Aucune bloquante.
- **Recommandé avant** TICKET-006 (rapprochement auto profite de refs banque riches).

## Risques et notes

- Variabilité formats banques FR (BNP, SG, CA) : documenter formats testés.
- Encodages MT940 : ISO-8859-1 vs UTF-8 — tenter les deux.
- Montants avec séparateur virgule dans MT940.

## Definition of Done

- Import CSV existant toujours fonctionnel (non-régression).
- Fixtures versionnées sans données réelles client.
