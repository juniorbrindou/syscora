# TICKET-040 — Audit : tracer l'export PDF des factures

| Champ | Valeur |
|---|---|
| **Phase** | 2 — Backend (+ vérif UI audit) |
| **Priorité** | P2 — Important |
| **Statut** | terminé |
| **Module** | Audit / Facturation |
| **Effort estimé** | S (0,5–1 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |
| **Dépendances** | [TICKET-002](./TICKET-002-audit-log-transversal.md) (service audit) · [TICKET-014](./TICKET-014-ui-pdf-factures.md) (bouton PDF frontend) |

## Contexte

Le journal d'audit (`GET /api/audit-logs`, page **Paramétrage → Journal d'audit**) trace déjà plusieurs actions sensibles : login, CRUD utilisateurs, création / émission / annulation de factures, clôture de période, imports bancaires, etc. (cf. ticket 002).

**Problème signalé :** après un **export PDF** d'une facture depuis la page Facturation, **aucune entrée n'apparaît** dans le journal d'audit. L'utilisateur a l'impression que l'audit est incomplet.

## Analyse technique

### Route concernée

`GET /api/factures/{facture_id}/pdf` — handler `export_facture_pdf` dans `backend/router_facturation.py`.

État actuel (lignes ~275–308) :

- Génère le PDF via `generate_facture_pdf`.
- Retourne une `Response` binaire.
- **Aucun appel à `log_audit`.**
- L'utilisateur courant n'est injecté que via `PermissionChecker(FACTURES_READ)` (underscore `_`), donc pas d'identifiant utilisateur disponible pour l'audit sans refactor léger.

### Actions facture déjà auditées

| Action | Route | Audit |
|---|---|---|
| Création | `POST /factures` | ✅ `CREATE` |
| Émission | `PATCH /factures/{id}/emettre` | ✅ `UPDATE` |
| Annulation | `PATCH /factures/{id}/annuler` | ✅ `UPDATE` |
| **Export PDF** | `GET /factures/{id}/pdf` | ❌ **absent** |

### Écart produit

L'export PDF est une **action métier sensible** (téléchargement de document comptable). Elle doit être traçable (« qui a exporté quelle facture, quand, depuis quelle IP »), au même titre que l'émission ou l'annulation.

> Note : le ticket 002 excluait volontairement l'audit des simples lectures GET. L'export PDF est une **exception** : c'est un téléchargement de document, pas une consultation JSON.

## Objectif

Enregistrer systématiquement une entrée `AuditLog` à chaque export PDF réussi (statut HTTP 200), visible dans le journal d'audit frontend.

## Spécification

### Backend — `export_facture_pdf`

1. Injecter `Request` et `current_user: models.User = Depends(get_current_user)` (ou conserver `PermissionChecker` + récupérer l'utilisateur).
2. Après validation métier (facture trouvée, statut EMISE ou PAYEE), avant ou après génération PDF :
   ```python
   log_audit(
       db,
       user_id=current_user.id,
       action=models.ActionAudit.UPDATE,  # ou EXPORT si enum étendu (voir ci-dessous)
       resource_type="Facture",
       resource_id=str(facture.id),
       details=f"Export PDF facture {facture.numero}",
       ip_address=get_client_ip(http_request),
       commit=True,
   )
   ```
3. Utiliser `commit=True` car la route ne modifie pas d'autres entités métier dans la même transaction.

### Action audit

**Option A (recommandée, sans migration)** : réutiliser `ActionAudit.UPDATE` avec un libellé explicite dans `details` (`Export PDF facture F-VTE-…`).

**Option B (optionnelle)** : ajouter `EXPORT = "EXPORT"` à l'enum `ActionAudit` + migration Alembic + badge dédié dans `frontend/src/app/pages/audit/audit.ts`.

### Tests

Ajouter dans `backend/tests/test_facturation_pdf.py` ou `test_audit.py` :

- Appeler `GET /api/factures/{id}/pdf` sur une facture EMISE authentifiée.
- Vérifier qu'une entrée `AuditLog` existe avec `resource_type="Facture"`, `resource_id=<id>`, détail contenant « Export PDF ».
- Vérifier qu'un export refusé (BROUILLON) **ne crée pas** d'entrée d'audit.

### Frontend (vérif minimale)

Aucun changement obligatoire si `action=UPDATE` : l'entrée apparaît déjà dans le tableau audit avec filtre `Facture`.

Si `EXPORT` est ajouté : étendre `actionBadge()` dans `audit.ts`.

## Lacunes audit connexes (hors périmètre immédiat, à planifier)

| Action | Route | Audit actuel |
|---|---|---|
| Export FEC | `GET /api/rapports/fec` | ❌ absent |
| Import CSV/OFX/MT940 | `POST …/import-*` | ✅ partiel (tresorerie) |
| Téléchargement rapports | divers GET | ❌ (lectures — OK sauf exports réglementaires) |

Un ticket ultérieur pourra couvrir une **matrice de couverture audit** complète (exports réglementaires, échecs d'export, etc.).

## Critères d'acceptation

- [ ] Chaque export PDF réussi crée une ligne dans `audit_logs`.
- [ ] L'entrée contient : `user_id`, `resource_type=Facture`, `resource_id`, IP, horodatage, détails avec numéro de facture.
- [ ] L'entrée est visible dans la page **Journal d'audit** (filtre `Facture` ou liste globale).
- [ ] Export refusé (404, 400 brouillon/annulée) → pas d'entrée d'audit.
- [ ] Test pytest automatisé vert.
- [ ] Pas de régression sur le téléchargement PDF (headers, content-type, filename).

## Definition of Done

- Correctif `router_facturation.py` + test(s).
- Ticket `terminé` → archivé `tickets/Epic 1/`.

## Fichiers impactés

- `backend/router_facturation.py`
- `backend/tests/test_facturation_pdf.py` ou `backend/tests/test_audit.py`
- (Optionnel) `backend/models.py` + migration si action `EXPORT`
- (Optionnel) `frontend/src/app/pages/audit/audit.ts`
