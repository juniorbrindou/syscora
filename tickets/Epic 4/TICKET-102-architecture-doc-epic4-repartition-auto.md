# TICKET-102 — Architecture & PRD Epic 4 — Répartition automatique

| Champ | Valeur |
|---|---|
| **Epic** | 4 — Répartition analytique automatique |
| **Version cible** | v4.0.0 |
| **Phase** | 1 — Architecture |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Documentation / Architecture |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | Epic 3 livré (101) |

## Contexte

Epic 3 (v3.0.0) a livré le multi-tenant. Syscora dispose déjà de répartitions **manuelles** par écriture (`RepartitionAnalytique`, `RepartitionLigne`, UI Epic 2 ticket 058). Le PRD Phase 2 prévoit un **moteur d'allocation automatique** pour ventiler les frais généraux sans saisie ligne par ligne.

## Objectif

Rédiger le document d'architecture Epic 4 formalisant :

- Modèle `RegleRepartition` (critères source, clé de répartition, période, statut)
- Types de clés supportées en v4.0 : **pourcentages fixes**, **clé répartie sur sections d'un axe**
- Flux : sélection écritures sources → application règle → génération `RepartitionAnalytique` (+ écritures filles si besoin)
- Mode **simulation** (dry-run) vs **exécution** (persistant + audit)
- Impact multi-tenant : règles scopées par tenant DB (aucune table master)

## Critères d'acceptation

- [ ] `tickets/Epic 4/ARCHITECTURE-REPARTITION-AUTO.md` rédigé avec schémas ASCII
- [ ] Schéma entités : `RegleRepartition`, `RegleRepartitionLigne`, `ExecutionRepartition`, `ExecutionRepartitionLigne`
- [ ] Énumération `TypeCleRepartition` documentée (FIXE, PROPORTIONNEL_SECTION, …)
- [ ] Algorithme d'arrondi documenté (somme montants = montant source, règle du centime sur dernière ligne)
- [ ] Matrice permissions (`ANALYTIQUE_READ` / `ANALYTIQUE_WRITE` / nouveau `REPARTITION_EXECUTE`)
- [ ] Liste fichiers impactés (models, migration, service, router, frontend)
- [ ] PRD mis à jour : section Epic 4 + lien architecture

## Definition of Done

- Document architecture relu et cohérent avec le modèle existant `RepartitionAnalytique`
- Ticket `terminé` → archivé `tickets/Epic 4/` après clôture Epic (ou racine jusqu'à fin epic)

## Fichiers impactés

- `tickets/Epic 4/ARCHITECTURE-REPARTITION-AUTO.md` (nouveau)
- `PRD.md`
- `tickets/PHASES.md`
