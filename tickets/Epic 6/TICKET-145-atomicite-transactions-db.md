# TICKET-145 — Atomicité transactions DB — logo upload, create_facture, set_permissions

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Backend qualité |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Transactions |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Trois zones de code présentent un risque d'incohérence données en cas d'erreur partielle :

1. **Upload logo** (`routers/admin/parametres.py`) : fichier écrit sur disque, puis `db.commit()`. Si le commit échoue, le fichier existe sur disque mais la DB ne le référence pas → logo fantôme.

2. **Création facture** (`routers/facturation/factures.py`) : la facture est créée (`db.flush()`), puis les lignes sont insérées une par une sans `try/except`. Si une ligne échoue, la facture existe sans lignes.

3. **Set permissions utilisateur** (`routers/admin/users.py`) : `db.query(UserPermission).delete()` sans `db.flush()` avant les insertions → risque de duplicates si contrainte unique violée.

## Objectif

Wrapper chaque opération multi-étape dans un `try/except` assurant le rollback DB **et** la cleanup fichier si applicable.

## Critères d'acceptation

### Upload logo
- [ ] `upload_logo()` : si `db.commit()` échoue, `dest.unlink(missing_ok=True)` est appelé avant de re-lever l'exception
- [ ] Si `dest.write_bytes(data)` échoue (disque plein), `db.rollback()` est appelé explicitement

### Création facture
- [ ] `create_facture()` : tout le bloc (facture + lignes + écriture GL) est dans un `try/except` avec `db.rollback()` en cas d'erreur
- [ ] En cas d'erreur, le numéro de facture généré n'est pas "consommé" (ou log d'avertissement)

### Set permissions
- [ ] `set_user_permissions()` : `db.flush()` ajouté après le `delete()` et avant les insertions
- [ ] Si l'insertion d'une permission échoue, toutes les permissions sont rollbackées (transaction atomique)

### Tests
- [ ] `test_logo_upload_db_failure` : mock `db.commit()` qui raise → vérifier fichier supprimé
- [ ] `test_create_facture_ligne_failure` : mock ligne échouante → vérifier aucune facture en DB
- [ ] `test_set_permissions_atomic` : vérifie que la liste complète est appliquée ou rien

## Definition of Done

- Aucune opération multi-étape sans rollback complet
- 3 tests unitaires couvrant les cas d'échec

## Fichiers impactés

- `backend/routers/admin/parametres.py`
- `backend/routers/facturation/factures.py`
- `backend/routers/admin/users.py`
- `backend/tests/test_atomicite_transactions.py` (créer)
