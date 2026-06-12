# TICKET-154 — Tests sécurité pytest + E2E permissions

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Tests |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 141, 142, 143, 144, 145, 146, 147 |

## Contexte

Les tickets 141–147 ajoutent des correctifs de sécurité et qualité qui nécessitent une couverture de tests dédiée. Sans tests, ces correctifs peuvent régresser silencieusement lors d'une future modification.

## Objectif

Créer une suite de tests couvrant les scenarios de sécurité critiques et valider les comportements attendus de chaque correctif.

## Critères d'acceptation

### Tests backend (pytest)

**Sécurité config (141)**
- [ ] `test_secret_key_blocks_prod_start` : mock `IS_PRODUCTION=True` + SECRET_KEY défaut → vérifie SystemExit ou ValueError
- [ ] `test_dev_start_with_default_key` : `IS_PRODUCTION=False` + SECRET_KEY défaut → pas d'erreur

**Permissions (144)**
- [ ] `test_comptable_sans_permission_facture_write_recoit_403` : user comptable sans FACTURES_WRITE → POST /factures → 403
- [ ] `test_manager_avec_factures_read_recoit_200` : user manager → GET /factures → 200
- [ ] `test_admin_acces_complet_factures` : admin → POST, GET, DELETE → 200/201
- [ ] `test_avoir_creation_sans_permission_403` : user sans FACTURES_WRITE → POST /avoirs → 403

**Transactions atomiques (145)**
- [ ] `test_create_facture_rollback_si_ligne_invalide` : mock écriture GL échouante → aucune facture en DB
- [ ] `test_upload_logo_fichier_supprime_si_db_echoue` : mock commit() raise → fichier temp absent

**Logs (146)**
- [ ] `test_password_masque_dans_logs` : path contenant `password=xxx` → log contient `***`

**Pagination (147)**
- [ ] `test_relances_paginees_par_defaut` : GET /relances → réponse PaginatedResponse avec meta
- [ ] `test_export_refuse_si_trop_de_lignes` : mock 15000 écritures → 413

### Tests E2E Playwright

- [ ] `security-permissions.spec.ts` créé :
  - Login as comptable sans permission factures → page `/factures` redirige ou affiche message d'autorisation
  - Tentative de création avoir sans permission → bouton désactivé ou 403 visible
  - Session expirée → redirection login sans boucle infinie (observable dans Network tab)

### Résultat attendu
- [ ] `pytest backend/tests/test_epic6_security.py` → tous verts
- [ ] `npx playwright test security-permissions.spec.ts` → tous verts

## Definition of Done

- Suite de tests sécurité créée et verte
- Intégrée dans `pytest` existant (pas de config supplémentaire)
- Documentée dans `CLAUDE.md`

## Fichiers impactés

- `backend/tests/test_epic6_security.py` (créer)
- `frontend/e2e/security-permissions.spec.ts` (créer)
