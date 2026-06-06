# TICKET-049 — api.service lettrage comptable

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Grand livre / Lettrage |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [TICKET-048](./TICKET-048-ui-page-lettrage-gl.md) · `router_lettrage.py` |

## Contexte

Les endpoints lettrage backend existent et sont testés (`backend/tests/test_lettrage.py`) :

- `GET /api/comptes/{compte_id}/lignes` (lignes filtrables)
- `POST /api/lettrage`
- `DELETE /api/lettrage?compte_id=&lettre=`

Aucune méthode correspondante dans `api.service.ts`.

## Objectif

Exposer les appels lettrage dans le service API frontend avec types TypeScript.

## Critères d'acceptation

- [ ] Types `LigneNonLettree`, `LettrageCreate`, `LettrageResponse` dans models
- [ ] `getLignesCompte(compteId, params?)` → liste paginée ou array
- [ ] `creerLettrage(payload)` → POST
- [ ] `supprimerLettrage(compteId, lettre)` → DELETE
- [ ] Page TICKET-048 utilise exclusivement ces méthodes

## Definition of Done

- Alignement strict sur schémas Pydantic backend

## Fichiers impactés

- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
- `frontend/src/app/pages/lettrage/`
