# TICKET-001 — Export PDF des factures

| Champ | Valeur |
|---|---|
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Module** | Facturation |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

L'audit Phase 2 confirme que le module facturation dispose du CRUD, de l'émission et de la génération d'écritures GL, mais **aucun export PDF** n'est implémenté. Aucune dépendance WeasyPrint ou ReportLab n'est présente dans `backend/requirements.txt`. La roadmap (`CLAUDE.md` §2d) et la Phase 3 frontend prévoient un aperçu PDF côté utilisateur.

## Problème actuel

- Pas de route API pour produire un document imprimable d'une facture émise.
- Impossible de transmettre une facture conforme (mentions légales, totaux, lignes) aux clients ou fournisseurs.
- Blocage fonctionnel pour la Phase 3 « Facturation (liste, création, aperçu PDF) ».

## Objectif

Exposer un endpoint backend qui génère un **PDF téléchargeable** pour une facture existante (statut `EMISE` ou `PAYEE`), avec un modèle de document professionnel et reproductible.

## Périmètre

### In scope

- Route `GET /api/factures/{facture_id}/pdf` (ou `POST` si préférence pour audit).
- Génération PDF côté serveur (WeasyPrint **ou** ReportLab — choix documenté dans la PR).
- Contenu minimal du PDF :
  - En-tête émetteur (paramètres société — voir notes)
  - Numéro, type (VENTE/ACHAT), dates facture et échéance
  - Coordonnées tiers (raison sociale, adresse si disponible)
  - Tableau des lignes : désignation, quantité, PU HT, montant HT, taux TVA, montant TTC
  - Totaux HT, TVA, TTC
  - Statut et notes
- Réponse HTTP : `Content-Type: application/pdf`, `Content-Disposition: attachment; filename="F-VTE-2026-0001.pdf"`.
- Permission : `factures.read` (ou équivalent existant).
- Refus si facture `BROUILLON` ou `ANNULEE` (400 avec message explicite).
- Test pytest : statut 200 + en-tête PDF `%PDF`, cas 404, cas 400 brouillon.

### Out of scope

- Personnalisation avancée par modèle utilisateur (templates multiples).
- Signature électronique / Factur-X.
- Envoi par email du PDF (couvert par un ticket futur).
- Frontend Angular (Phase 3).

## Critères d'acceptation

- [x] Une facture `EMISE` ou `PAYEE` retourne un PDF valide (< 5 s en local sur facture standard).
- [x] Le PDF contient toutes les lignes et totaux cohérents avec l'API JSON `GET /factures/{id}`.
- [x] Facture `BROUILLON` → HTTP 400, message « La facture doit être émise pour générer un PDF ».
- [x] Facture inexistante → HTTP 404.
- [x] Utilisateur sans permission → HTTP 403.
- [x] Dépendance ajoutée à `requirements.txt` avec version pinée.
- [x] Documentation OpenAPI (description route + response class `application/pdf`).

## Tâches techniques

### 1. Choix bibliothèque

| Option | Avantages | Inconvénients |
|---|---|---|
| **WeasyPrint** | HTML/CSS → PDF, maintenance template facile | Dépendances système (Cairo, Pango) en Docker |
| **ReportLab** | Pur Python, déploiement simple | Mise en page plus verbeuse en code |

**Recommandation :** WeasyPrint si l'image Docker peut installer les libs ; sinon ReportLab pour simplicité CI.

### 2. Backend

1. Créer `backend/pdf_service.py` (ou `services/facture_pdf.py`) :
   - `generate_facture_pdf(facture: Facture, societe: dict) -> bytes`
2. Ajouter route dans `router_facturation.py` :
   - Charger facture avec `joinedload` tiers + lignes + taux_tva
   - Appeler le service PDF
   - Retourner `StreamingResponse` ou `Response(content=..., media_type="application/pdf")`
3. Paramètres société émettrice :
   - **Option A (MVP)** : variables d'environnement (`SOCIETE_NOM`, `SOCIETE_ADRESSE`, `SOCIETE_SIRET`, …)
   - **Option B** : table `ParametresSociete` — reporter si hors scope
4. Template HTML Jinja2 (si WeasyPrint) dans `backend/templates/facture.html` + CSS dédié.

### 3. Infrastructure

- Mettre à jour `Dockerfile` backend si WeasyPrint (paquets `libpango`, etc.).
- Documenter dans `README.md` ou commentaire Dockerfile.

### 4. Tests

- `tests/test_facturation_pdf.py` :
  - Fixture facture émise avec 2 lignes
  - Assert magic bytes `%PDF`
  - Assert taille > 1 Ko

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/router_facturation.py` | Ajout route PDF |
| `backend/pdf_service.py` | Nouveau |
| `backend/templates/facture.html` | Nouveau (si WeasyPrint) |
| `backend/requirements.txt` | Nouvelle dépendance |
| `backend/Dockerfile` | Libs système éventuelles |
| `backend/tests/test_facturation_pdf.py` | Nouveau |
| `backend/permissions.py` | Vérifier permission lecture factures |

## Dépendances

- Aucune dépendance bloquante sur d'autres tickets.
- Frontend Phase 3 consommera cette route.

## Risques et notes

- WeasyPrint en Windows dev local peut être pénible → documenter l'usage Docker pour génération PDF.
- Mentions légales françaises (SIRET, TVA intracommunautaire) : prévoir champs env même vides pour éviter régression ultérieure.
- Encodage caractères accentués : tester avec libellés « Préstation été — 20 % ».

## Definition of Done

- PR mergée avec tests verts.
- Route testée manuellement via Swagger `/docs`.
- Pas de régression sur routes facturation existantes.
