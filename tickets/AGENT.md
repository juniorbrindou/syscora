# Playbook agent — backlog tickets backend

Document de référence pour l'exécution autonome des tickets.  
La règle Cursor `.cursor/rules/tickets-workflow.mdc` pointe ici.

## Ordre d'exécution Epic 4 (actif)

Traiter les tickets 102–115 dans l'ordre de `tickets/STATUS.md` :

| Ordre | ID | Dépendances hard |
|---|---|---|
| 1 | TICKET-102 | Epic 3 livré |
| 2 | TICKET-103 | 102 |
| 3 | TICKET-104 | 102 |
| 4 | TICKET-105 | 104 |
| 5 | TICKET-106 | 104, 105 |
| 6 | TICKET-107 | 106 |
| 7 | TICKET-108 | 105 |
| 8 | TICKET-109 | 107 |
| 9 | TICKET-110 | 109 |
| 10 | TICKET-111 | 110, 107 |
| 11 | TICKET-112 | 111 |
| 12 | TICKET-113 | 107, 108 |
| 13 | TICKET-114 | 112, 108 |
| 14 | TICKET-115 | 113, 114 |

## Décisions produit Epic 4 (ne pas demander à l'utilisateur)

| Sujet | Décision |
|---|---|
| Types de clés v4.0 | `FIXE` (pourcentages) + `PROPORTIONNEL_SECTION` (poids sections) — pas de clé effectifs/CA en v4.0 |
| Écriture déjà répartie | Skip avec warning en batch, pas de écrasement |
| Période clôturée | Refus exécution HTTP 400 |
| Arrondi | Centime sur dernière ligne pour garantir somme = montant source |
| Simulation | Aucune écriture `RepartitionAnalytique` persistée |
| Permission exécution | Nouvelle permission `REPARTITION_EXECUTE` ou réutiliser `ANALYTIQUE_WRITE` |
| Écritures filles GL | Hors scope v4.0 — répartition sur `EcritureAnalytique` existante uniquement |

## Ordre d'exécution Epic 1 (archivé)

Traiter les tickets dans cet ordre (colonne **Ordre** dans `STATUS.md`) :

| Ordre | ID | Dépendances hard |
|---|---|---|
| 1 | TICKET-009 | — |
| 2 | TICKET-003 | — |
| 3 | TICKET-002 | — |
| 4 | TICKET-001 | — |
| 5 | TICKET-004 | — |
| 6 | TICKET-007 | — |
| 7 | TICKET-005 | — |
| 8 | TICKET-008 | TICKET-003, TICKET-009 |
| 9 | TICKET-006 | TICKET-005 (recommandé, pas bloquant) |
| 10 | TICKET-010 | TICKET-003 |

## Assignation et traitement

| Moment | Champs à remplir | Où |
|---|---|---|
| Démarrage (`en cours`) | **Assigné à**, **Assigné le** | Ticket + `STATUS.md` |
| Livraison (`terminé`) | **Traité par**, **Traité le** | Ticket + `STATUS.md` |

- **Assigné à** : responsable prévu (humain ou `Cursor Agent`).
- **Traité par** : auteur effectif du code (peut différer si reprise).
- Modèle vierge : [TEMPLATE.md](./TEMPLATE.md).

## Décisions produit (ne pas demander à l'utilisateur)

| Sujet | Décision |
|---|---|
| TICKET-001 PDF | **ReportLab** (pur Python, pas de libs système) sauf si WeasyPrint déjà dans Docker |
| TICKET-001 société | Variables env `SOCIETE_NOM`, `SOCIETE_ADRESSE`, `SOCIETE_SIRET`, `SOCIETE_TVA` avec valeurs demo dans seed |
| TICKET-003 date hors période | Autoriser saisie si aucune `PeriodeComptable` ne couvre la date |
| TICKET-004 suppression ligne budget | `SUPPRESSION` → mettre `montant_prevu = 0`, conserver la ligne |
| TICKET-006 rapprochement | Option A : table pivot `RapprochementBancaire` |
| TICKET-007 axe analytique | Fallback compte seul + `meta.approximation_analytique: true` si pas de ventilation |
| TICKET-008 annulation facture EMISE | Supprimer écriture GL si non locked ; HTTP 400 si locked |
| TICKET-008 auxiliaire tiers | Auto-création `411{tiers.id:04d}` / `401{tiers.id:04d}` à la création tiers |
| TICKET-008 échec config PCG | HTTP 422 + rollback, facture reste BROUILLON |
| TICKET-010 réouverture | Refuser si période ultérieure même exercice déjà clôturée |
| TICKET-010 feature flag | Pas de flag ; permission `periodes.write` suffit |

## Environnement

### Prérequis

```powershell
# Racine projet
docker-compose up -d          # optionnel
cd backend
pip install -r requirements.txt
pytest                        # baseline avant premier ticket
```

### Variables backend (`backend/.env`)

```
DATABASE_URL=postgresql://...
SECRET_KEY=...
```

### Commandes par type de ticket

| Action | Commande |
|---|---|
| Tests complets | `cd backend && pytest` |
| Test fichier | `cd backend && pytest tests/test_gl_equilibre.py -v` |
| Migration | `cd backend && alembic revision --autogenerate -m "TICKET-NNN ..."` puis `alembic upgrade head` |
| API locale | `cd backend && python -m uvicorn main:app --reload --port 8501` |

## Checklist fin de ticket

- [ ] Critères d'acceptation cochés dans `tickets/TICKET-NNN-*.md`
- [ ] `tickets/STATUS.md` mis à jour (statut, assignation, traitement, commit)
- [ ] En-tête ticket : `Statut`, **Traité par**, **Traité le**
- [ ] Commit créé avec préfixe `feat(compta): TICKET-NNN`
- [ ] Aucun fichier secret (.env) commité

## Mise à jour STATUS.md

Après chaque ticket, modifier la ligne correspondante :

```
| Statut | terminé |
| Assigné à | Nom ou Cursor Agent |
| Assigné le | YYYY-MM-DD |
| Traité par | Nom de l'auteur réel du code |
| Traité le | YYYY-MM-DD |
| Commit | abc1234 |
| Notes | optionnel |
```

Puis mettre à jour **Prochain ticket** en tête de `STATUS.md`.

## Mise à jour en-tête ticket

Dans chaque `TICKET-NNN-*.md`, table en haut :

```markdown
| **Statut** | terminé |
| **Assigné à** | … |
| **Assigné le** | YYYY-MM-DD |
| **Traité par** | … |
| **Traité le** | YYYY-MM-DD |
```

- **Assigné à** : responsable au démarrage (`en cours`)
- **Traité par** : auteur à la livraison (`terminé` / `revue`) — peut différer si reprise par une autre personne
- **Archivage Epic 4** : déplacer vers `tickets/Epic 4/` et indexer dans `Epic 4/README.md`
- **Archivage Epic 3** : `tickets/Epic 3/` (ne pas déplacer)
- **Archivage Epic 2** : `tickets/Epic 2/`
- **Epic 1** : tickets 001–041 dans `tickets/Epic 1/` (ne pas déplacer)

Valeurs statut : `ouvert` | `en cours` | `revue` | `terminé`

## Reprise après interruption

1. Lire `tickets/STATUS.md` → ligne `en cours` ou **Prochain ticket**
2. Si `en cours` sans commit : inspecter `git status` et reprendre ou reset propre
3. Ne pas re-traiter les tickets `terminé`

## Fichiers par ticket (rappel rapide)

| ID | Fichiers principaux |
|---|---|
| 009 | `gl_validation.py`, `schemas.py`, `router_grand_livre.py` |
| 003 | `periode_service.py`, `router_periodes.py`, routers GL/facture/paiement |
| 002 | `audit_service.py`, routers listés dans ticket |
| 001 | `pdf_service.py`, `router_facturation.py`, `requirements.txt` |
| 004 | `models.py`, migration, `router_budget.py` |
| 007 | `budget_service.py`, `router_budget.py` |
| 005 | `import_bancaire/`, `router_tresorerie.py` |
| 008 | `facturation_comptable.py`, migration, `router_tiers.py` |
| 006 | `matching_service.py`, migration pivot, `router_tresorerie.py` |
| 010 | `periode_service.py`, `router_periodes.py` |
