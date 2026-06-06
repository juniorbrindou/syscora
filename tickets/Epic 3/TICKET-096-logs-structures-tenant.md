# TICKET-096 — Logs structurés : champ tenant_slug systématique

| Champ | Valeur |
|---|---|
| **Epic** | 3 — Entreprise & montée en charge |
| **Version cible** | v3.0.0 |
| **Phase** | 4 — Industrialisation prod |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Observabilité |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | TICKET-078 |

## Contexte

Le middleware de logging existant (dans `main.py`) enregistre `method`, `path`, `status_code`, `duration_ms`, `trace_id`. En multi-tenant, sans `tenant_slug` dans les logs, il est impossible de filtrer les logs par client ou d'investiguer un incident tenant par tenant.

## Objectif

Étendre le middleware de logging pour inclure `tenant_slug` dans chaque log de requête. Ajouter un contexte tenant dans les logs des services métier (audit, facturation, budget).

## Critères d'acceptation

- [ ] Middleware logging (`main.py`) : ajout de `tenant_slug` dans chaque log de requête (depuis `request.state.tenant_slug`, `"master"` si absent)
- [ ] Format JSON structuré : `{"timestamp": ..., "method": ..., "path": ..., "tenant": ..., "status": ..., "duration_ms": ..., "trace_id": ...}`
- [ ] `audit_service.py` : `log_audit()` inclut `tenant_slug` dans le champ `details`
- [ ] `logging_config.py` : filtre Python logging qui injecte `tenant_slug` depuis le contexte de la requête (via `contextvars`)
- [ ] Niveau de log configurable par tenant via `TenantConfig` (ex: `log_level=DEBUG` pour un tenant en debug)
- [ ] En production : format JSON (lisible par Loki/ELK) ; en dev : format lisible humain
- [ ] Aucune donnée sensible dans les logs : pas de montants, pas de noms de tiers, pas de tokens

## Definition of Done

- Chaque log de requête contient `tenant_slug`
- Filtre par tenant opérationnel dans les outils de log
- Ticket `terminé` → archivé `tickets/Epic 3/`

## Fichiers impactés

- `backend/main.py` (middleware logging)
- `backend/logging_config.py`
- `backend/audit_service.py`
