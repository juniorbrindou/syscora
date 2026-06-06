# TICKET-002 — Audit log transversal

| Champ | Valeur |
|---|---|
| **Priorité** | P1 — Critique |
| **Statut** | terminé |
| **Module** | Transversal / Sécurité |
| **Effort estimé** | M (3–5 j) |
| **Assigné à** | Cursor Agent |
| **Assigné le** | 2026-06-05 |
| **Traité par** | Cursor Agent |
| **Traité le** | 2026-06-05 |

## Contexte

Le modèle `AuditLog` existe (`models.py`), la migration initiale est en place, et la lecture est exposée via `GET /api/audit-logs` (`router_me.py`, permission `audit.read`). En revanche, **l'écriture est quasi inexistante** : seules la mise à jour de profil et le changement de mot de passe appellent `_audit()`, fonction privée non réutilisable ailleurs.

## Problème actuel

- Aucune trace des actions sensibles : login, création/suppression d'écritures GL, émission/annulation de factures, clôture de période, paiements, modifications utilisateurs.
- `_audit()` dans `router_me.py` fait un `db.commit()` isolé — pattern fragile si appelé au milieu d'une transaction métier.
- Les valeurs d'enum `ActionAudit` incluent `LOGIN`, `LOGOUT`, `CREATE`, `UPDATE`, `DELETE` mais ne sont pas exploitées.

## Objectif

Mettre en place un **service d'audit centralisé** et l'intégrer de façon systématique sur les routes à fort impact, pour répondre à l'exigence roadmap « qui a fait quoi, quand ».

## Périmètre

### In scope

1. **Module partagé** `backend/audit_service.py` :
   - `log_audit(db, *, user_id, action, resource_type, resource_id, details=None, ip=None, commit=False)`
   - Ne pas committer par défaut : laisser la transaction appelante gérer le commit (éviter double commit).
   - Helper optionnel `get_client_ip(request: Request) -> str | None`.

2. **Middleware ou dependency** pour capturer l'IP sur les routes auditées (FastAPI `Request`).

3. **Intégration minimale obligatoire** sur les routes suivantes :

   | Router | Actions auditées | ActionAudit |
   |---|---|---|
   | `router_auth.py` | Login réussi, logout, échec login (optionnel) | LOGIN, LOGOUT |
   | `router_users.py` | CRUD utilisateur, changement rôle/permissions | CREATE, UPDATE, DELETE |
   | `router_grand_livre.py` | Création, suppression, verrouillage écriture | CREATE, DELETE, UPDATE |
   | `router_facturation.py` | Création, émission, annulation facture | CREATE, UPDATE, DELETE |
   | `router_periodes.py` | Clôture période | UPDATE |
   | `router_paiements.py` | Enregistrement, annulation paiement | CREATE, DELETE |
   | `router_budget.py` | Création, suppression, verrouillage budget | CREATE, DELETE, UPDATE |
   | `router_tresorerie.py` | Import CSV, rapprochement manuel | CREATE, UPDATE |

4. Refactoriser `router_me.py` pour utiliser le service partagé (supprimer `_audit` local).

5. Tests :
   - Login crée une entrée `AuditLog` avec `action=LOGIN`.
   - Émission facture crée entrée avec `resource_type=Facture`, `resource_id=<id>`.
   - Liste audit filtrée par `resource_type`.

### Out of scope

- Rétention / archivage des logs (> 1 an).
- Export SIEM.
- Audit des lectures (GET) — trop volumineux.
- Frontend page audit (Phase 3).

## Critères d'acceptation

- [x] `audit_service.log_audit` importable depuis n'importe quel router sans import circulaire.
- [x] Aucun `db.commit()` dans `log_audit` par défaut ; les tests confirment rollback transactionnel si l'action métier échoue après log (log non persisté).
- [x] Au moins **8 routers** écrivent des logs sur les actions listées.
- [x] `GET /audit-logs` retourne les nouvelles entrées avec `user_email` peuplé.
- [x] Login et émission facture couverts par tests pytest.
- [x] Documentation courte dans `audit_service.py` (quand committer vs flush).

## Tâches techniques

### Phase A — Service (1 j)

```python
# backend/audit_service.py — structure cible
def log_audit(
    db: Session,
    *,
    user_id: int | None,
    action: ActionAudit,
    resource_type: str,
    resource_id: str | None = None,
    details: str | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    entry = AuditLog(...)
    db.add(entry)
    db.flush()  # disponible pour FK sans commit
    return entry
```

### Phase B — Intégration routers (2 j)

- Pattern dans chaque handler :

```python
log_audit(db, user_id=current_user.id, action=ActionAudit.CREATE,
          resource_type="Facture", resource_id=str(facture.id),
          details=f"Émission facture {facture.numero}", ip_address=client_ip)
```

- Injecter `Request` là où l'IP est requise.

### Phase C — Auth (0,5 j)

- `router_auth.py` : après login réussi, log `LOGIN` (user_id connu).
- Logout : log `LOGOUT` si endpoint existe.

### Phase D — Tests & migration (0,5 j)

- Pas de migration schéma nécessaire sauf ajout index `(resource_type, created_at)` — optionnel, ticket séparé si perf requise.

## Fichiers impactés

| Fichier | Action |
|---|---|
| `backend/audit_service.py` | **Nouveau** |
| `backend/router_me.py` | Refactor → service partagé |
| `backend/router_auth.py` | Logs LOGIN/LOGOUT |
| `backend/router_users.py` | Logs CRUD |
| `backend/router_grand_livre.py` | Logs écritures |
| `backend/router_facturation.py` | Logs factures |
| `backend/router_periodes.py` | Log clôture |
| `backend/router_paiements.py` | Logs paiements |
| `backend/router_budget.py` | Logs budget |
| `backend/router_tresorerie.py` | Logs import/rapprochement |
| `backend/tests/test_audit.py` | **Nouveau** |

## Dépendances

- Aucune bloquante.
- Recommandé **avant** TICKET-003 pour tracer les tentatives de saisie refusées (optionnel : log refus avec détails).

## Risques et notes

- **Performance** : un `flush()` par action acceptable ; éviter log synchrone sur endpoints très fréquents (listes).
- **PII** : ne pas stocker mots de passe ni tokens dans `details`.
- **Cohérence enum** : aligner noms `resource_type` (PascalCase singulier : `Facture`, `EcritureGrandLivre`).

## Definition of Done

- Revue sécurité : champs `details` sans données sensibles.
- Couverture tests sur au moins login + facture + clôture période.
- `_audit` supprimé de `router_me.py`.
