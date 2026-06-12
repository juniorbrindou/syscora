# TICKET-172 — Tests E2E Playwright Epic 7

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Frontend / Tests E2E |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 166, 167, 168, 169, 170 |

## Contexte

8 specs Playwright existent dans `frontend/e2e/`. Les parcours critiques de l'Epic 7 — en particulier le cycle devis → facture, colonne vertébrale de la release — doivent être vérifiés en conditions réelles.

## Objectif

3 nouvelles specs couvrant les parcours bout en bout.

## Specs

### `devis.spec.ts`
1. Créer un devis avec un article du catalogue → totaux corrects
2. Envoyer → badge ENVOYE
3. Accepter → badge ACCEPTE
4. Convertir → message succès, facture BROUILLON visible dans `/factures`
5. Tenter de modifier un devis ENVOYE → action indisponible
6. Télécharger le PDF (vérifier le download event)

### `articles-recurrentes.spec.ts`
1. CRUD article : créer, retrouver dans la liste, modifier le prix
2. Créer une facture en sélectionnant l'article → désignation/prix préremplis
3. Créer un modèle récurrent mensuel → « Générer maintenant » → facture créée
4. Pause du modèle → badge « en pause »

### `pieces-jointes-facturx.spec.ts`
1. Attacher un PDF à une facture → visible dans la liste, retéléchargeable
2. Uploader un fichier interdit (.exe) → message d'erreur français, liste inchangée
3. Factur-X sur facture dont le tiers n'a pas de SIRET → modale champs manquants
4. Compléter le tiers → Factur-X téléchargé

## Critères d'acceptation

- [ ] 3 specs créées suivant les helpers existants (`loginAsAdmin`, `BASE`)
- [ ] Sélecteurs robustes (rôles/labels, pas de classes CSS volatiles)
- [ ] `npx playwright test` vert en local (backend + frontend lancés)
- [ ] Aucune régression sur les 8 specs existantes

## Definition of Done

- Suite E2E complète verte, screenshots d'échec exploitables

## Fichiers impactés

- `frontend/e2e/devis.spec.ts` (créer)
- `frontend/e2e/articles-recurrentes.spec.ts` (créer)
- `frontend/e2e/pieces-jointes-facturx.spec.ts` (créer)
