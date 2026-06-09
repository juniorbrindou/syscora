# TICKET-121 — API REST clôture d'exercice

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 2 — Backend clôture |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Backend / API |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-09 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-09 |
| **Dépendances** | 120 |

## Contexte

Le service de clôture (ticket 120) doit être exposé via des endpoints REST consommables par le frontend Angular. Le router gère aussi le CRUD des exercices comptables.

## Objectif

Créer `backend/router_exercices.py` et l'enregistrer dans `main.py`.

## Critères d'acceptation

- [ ] Fichier `backend/router_exercices.py` créé avec les endpoints suivants, tous préfixés `/api/exercices` :

| Méthode | Chemin | Rôle | Permission |
|---|---|---|---|
| GET | `/` | Liste exercices (filtres : annee, statut) + pagination | `exercice.read` |
| POST | `/` | Créer un exercice (annee, date_debut, date_fin) | `exercice.write` |
| GET | `/{id}` | Détail exercice + stats (nb_periodes, nb_ecritures) | `exercice.read` |
| PUT | `/{id}` | Modifier date_debut/date_fin (uniquement si statut OUVERT) | `exercice.write` |
| GET | `/{id}/preview-cloture` | Simulation résultat sans persistance | `exercice.read` |
| POST | `/{id}/cloture` | Lancer la clôture complète | `exercice.cloture` |
| POST | `/{id}/annuler-cloture` | Annuler si EN_COURS_CLOTURE uniquement | `exercice.cloture` |

- [ ] Réponses API conformes `ApiResponse[T]` et `PaginatedResponse[T]`
- [ ] Erreurs sémantiques :
  - `EXERCICE_DEJA_CLOS` (HTTP 409) si tentative de clôture sur exercice déjà CLOS
  - `PERIODES_NON_CLOSES` (HTTP 422) avec liste des périodes encore ouvertes
  - `ECRITURES_BROUILLON` (HTTP 422) avec count des écritures en brouillon
  - `EXERCICE_ANNEE_DUPLIQUEE` (HTTP 409) si doublon `(tenant_id, annee)`
- [ ] Permissions créées dans le seeder si absentes :
  - `exercice.read`, `exercice.write`, `exercice.cloture`
  - `exercice.cloture` attribué aux rôles `admin` et `comptable`
- [ ] Enregistrement dans `main.py` :
  - `app.include_router(router_exercices.router, prefix="/api/exercices", tags=["exercices"])`
- [ ] `pytest` : tests d'intégration couvrant tous les endpoints (succès + erreurs métier)

## Definition of Done

- Tous les endpoints répondent correctement
- Tests d'intégration verts
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/router_exercices.py` (nouveau)
- `backend/main.py`
- `backend/tests/test_router_exercices.py` (nouveau)
