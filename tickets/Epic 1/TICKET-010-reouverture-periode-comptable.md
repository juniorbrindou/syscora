# TICKET-010 — Réouverture contrôlée d'une période comptable

| Champ | Valeur |
|---|---|
| **Priorité** | P3 — Amélioration |
| **Statut** | terminé |
| **Module** | Périodes comptables |
| **Effort estimé** | S (1–2 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | TICKET-003 |

## Contexte

La clôture (`PATCH /api/periodes/{id}/cloturer`) verrouille les écritures et marque `PeriodeComptable.is_closed = True`. Il n'existe **aucune route inverse** pour réouvrir une période en cas d'erreur de clôture prématurée — pratique courante en comptabilité avec traçabilité renforcée.

TICKET-003 ajoutera le blocage de saisie sur période clôturée ; sans réouverture, toute correction exigerait des contournements dangereux.

## Problème actuel

- Période clôturée par erreur → blocage total jusqu'à intervention SQL manuelle.
- Pas d'audit sur réouverture (à coupler TICKET-002).
- Pas de motif obligatoire documenté.

## Objectif

Exposer une réouverture **administrative**, tracée et permissionnée, qui déverrouille les écritures de la période et repasse `is_closed = False`.

## Périmètre

### In scope

#### Route

```
PATCH /api/periodes/{id}/reouvrir
Body: { motif: str }   # min 10 caractères
Permission: periodes.write (+ option role admin only)
```

#### Comportement

1. Vérifier `periode.is_closed == True` sinon 400 « Période déjà ouverte ».
2. **Option métier (recommandée)** : refuser si une période **ultérieure** du même exercice est déjà clôturée (intégrité chronologique).
3. Déverrouiller écritures GL de la plage date (inverse exact de clôture) : `is_locked = False`.
4. Mettre à jour période :
   - `is_closed = False`
   - `closed_at = None`
   - `closed_by_id = None`
   - Conserver historique via audit log (TICKET-002), pas via colonnes période.
5. Réponse : `{ message: "Période réouverte — N écritures déverrouillées", data: PeriodeResponse }`.

#### Tests

- Clôturer → réouvrir → créer écriture dans plage → 201.
- Réouvrir période déjà ouverte → 400.
- Réouvrir sans motif → 422.
- Réouvrir si période suivante clôturée → 400 (si règle activée).

### Out of scope

- Réouverture partielle (quelques écritures seulement).
- Workflow approbation double (4 yeux).
- Notification email DAF.

## Critères d'acceptation

- [x] Route documentée OpenAPI avec body `motif` requis.
- [x] Écritures déverrouillées = même ensemble que verrouillées à la clôture (utiliser bounds partagés `periode_service`).
- [x] Audit log `UPDATE` avec `details` contenant motif (TICKET-002).
- [x] Permission stricte vérifiée.
- [x] Tests pytest couvrant cycle clôturer → réouvrir → saisie.

## Tâches techniques

1. Factoriser `_periode_bounds()` dans `periode_service.py` (TICKET-003).
2. Ajouter `reouvrir_periode()` dans `router_periodes.py`.
3. Schema `PeriodeReouvrirRequest`.
4. Tests `tests/test_periodes_reouverture.py`.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/periode_service.py` | Bounds + helper unlock |
| `backend/router_periodes.py` | Route réouvrir |
| `backend/schemas.py` | Request body |
| `backend/tests/test_periodes_reouverture.py` | **Nouveau** |

## Dépendances

- **TICKET-003** : service période partagé obligatoire.
- **TICKET-002** : audit réouverture.

## Risques et notes

- Réouverture en production = action sensible ; logger `motif` en audit obligatoire.
- Environnements réglementés : certains interdisent réouverture — feature flag `ALLOW_PERIODE_REOPEN=true` en env.

## Definition of Done

- Cycle complet clôture/réouverture/saisie validé manuellement.
- Règle période ultérieure clôturée documentée et testée.
