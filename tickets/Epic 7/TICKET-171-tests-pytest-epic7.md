# TICKET-171 — Tests pytest Epic 7 — articles, devis, récurrentes, PJ, Factur-X

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Tests |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 158, 159, 160, 161, 162, 163, 164 |

## Contexte

La suite pytest compte 43 fichiers. Chaque bloc Epic 7 doit être couvert au même niveau que les Epics précédentes (workflow, erreurs, sécurité).

## Objectif

Couvrir les 5 blocs backend avec des tests d'intégration et de sécurité.

## Couverture attendue

### `test_articles.py`
- CRUD complet ; 409 code dupliqué (message français, pas de code brut) ; désactivation logique si référencé ; permissions 403

### `test_devis.py`
- Numérotation `DEV-YYYYMMDD-NNNNN` séquentielle
- Toutes les transitions valides + tous les refus (422) avec messages français
- Modification/suppression hors BROUILLON → 422
- EXPIRE dérivé : devis ENVOYE avec validité passée retourné EXPIRE
- Totaux recalculés serveur (lignes falsifiées côté client ignorées)
- Conversion : ACCEPTE → facture BROUILLON correcte (lignes, totaux, reference_externe) ; double conversion → 409 ; atomicité (échec création facture → devis reste ACCEPTE)

### `test_factures_recurrentes.py`
- Calcul `prochaine_emission` sur les 4 périodicités ; jour 29–31 refusé (422)
- `generer_factures_dues` : facture créée, date avancée, compteur incrémenté
- Idempotence : second appel le même jour → 0 facture
- Rattrapage : retard de 3 mois → 1 seule facture
- `date_fin` atteinte → modèle désactivé
- Advisory lock : `pg_try_advisory_lock` simulé/vérifié — exécution concurrente n'aboutit qu'une fois

### `test_pieces_jointes.py`
- Upload OK (PDF) ; extension interdite → 422 ; > 10 Mo → 413 ; parent inexistant → 404
- Path traversal : nom `../../evil.sh` neutralisé (fichier stocké sous uuid)
- MIME spoofé (exe renommé .pdf) → 422
- Atomicité : échec commit → fichier disque absent
- Download : Content-Disposition avec nom original ; permission du parent exigée (403)

### `test_facturx.py`
- Génération sur facture EMISE conforme → PDF non vide, XML extractible en round-trip, totaux identiques
- Ventilation TVA multi-taux exacte (Decimal)
- `/verifier` : tiers sans SIRET → `conforme=false` + champ listé en français
- BROUILLON / ANNULEE / ACHAT → 422

## Critères d'acceptation

- [ ] 5 fichiers de tests créés, ≥ 30 tests au total
- [ ] `python -m pytest backend/tests/` entièrement vert (aucune régression sur les 43 fichiers existants)
- [ ] Fixtures réutilisant `conftest.py` existant (client authentifié, DB test)

## Definition of Done

- Suite complète verte en local et dans le conteneur

## Fichiers impactés

- `backend/tests/test_articles.py` (créer)
- `backend/tests/test_devis.py` (créer)
- `backend/tests/test_factures_recurrentes.py` (créer)
- `backend/tests/test_pieces_jointes.py` (créer)
- `backend/tests/test_facturx.py` (créer)
