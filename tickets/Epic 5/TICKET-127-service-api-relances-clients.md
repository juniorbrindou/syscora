# TICKET-127 — Service + API relances clients email

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 5 — Backend relances |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Backend / Service |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 119 |

## Contexte

Les factures émises et non payées n'ont aucun mécanisme de suivi ou de relance. Le service SMTP est déjà en place (`email_service.py`). Il s'agit de créer le workflow de relance : détection des factures en retard, envoi d'email, historique par tiers, niveaux de relance.

## Objectif

Créer `backend/relance_service.py` et `backend/router_relances.py`.

## Critères d'acceptation

- [x] Fichier `backend/relance_service.py` avec :

### `get_factures_a_relancer(db, tenant_id, jours_retard=0) → list[FactureRetardInfo]`
- Retourne les factures `statut=EMISE` dont `date_echeance < aujourd'hui - jours_retard`
- Joint `Tiers` pour récupérer l'email du contact
- Retourne `FactureRetardInfo` : `{facture_id, numero, tiers_nom, tiers_email, montant_ttc, date_echeance, jours_retard, nb_relances_anterieures}`

### `envoyer_relance(db, tenant_id, facture_id, niveau, email_dest, objet, corps, current_user) → RelanceClient`
- Appelle `email_service.send_email(to=email_dest, subject=objet, body=corps)`
- Si envoi OK : créer `RelanceClient(statut=ENVOYEE)`
- Si envoi KO (exception SMTP) : créer `RelanceClient(statut=ECHEC)` + logger l'erreur
- AuditLog CREATE

### `get_templates_relance(niveau: int) → dict`
- Retourne sujet et corps pré-remplis selon le niveau :
  - Niveau 1 : "Rappel amiable — Facture {numero} en attente de règlement"
  - Niveau 2 : "Relance — Facture {numero} — Règlement urgent requis"
  - Niveau 3 : "Mise en demeure — Facture {numero} — Action requise sous 8 jours"

- [x] Fichier `backend/router_relances.py` avec les endpoints préfixés `/api/relances` :

| Méthode | Chemin | Description |
|---|---|---|
| GET | `/factures-en-retard` | Factures à relancer (param : jours_retard défaut 0) |
| POST | `/` | Créer et envoyer une relance |
| GET | `/` | Liste relances (filtres : tiers_id, facture_id, statut, niveau) |
| GET | `/templates` | Templates d'email par niveau (1, 2, 3) |
| GET | `/tiers/{tiers_id}` | Historique relances par tiers |

- [x] Structure `POST /` body :
  ```json
  {
    "facture_id": 42,
    "niveau": 1,
    "email_destinataire": "client@example.com",
    "objet": "Rappel — Facture VT-20250115-00042",
    "corps": "Madame, Monsieur, ..."
  }
  ```
- [x] Niveau auto-suggéré : `nb_relances_anterieures + 1` (plafonné à 3)
- [x] Permission : `facturation.write` (implémentée via `factures.write` existante)
- [x] Enregistrement dans `main.py`
- [x] `pytest` : envoyer relance (mock SMTP), relance échouée, liste par tiers, templates

## Definition of Done

- Relances envoyées et tracées en BDD
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/relance_service.py` (nouveau)
- `backend/router_relances.py` (nouveau)
- `backend/main.py`
- `backend/tests/test_relances.py` (nouveau)
