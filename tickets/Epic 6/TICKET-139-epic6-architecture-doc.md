# TICKET-139 — Architecture doc + PRD Epic 6

| Champ | Valeur |
|---|---|
| **Epic** | 6 — Sécurité, Qualité & Infrastructure |
| **Version cible** | v6.0.0 |
| **Phase** | Architecture |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Documentation |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Audit complet réalisé le 2026-06-11 ayant identifié 21 problèmes couvrant sécurité, qualité code et infrastructure. Cette Epic doit être documentée avant d'être traitée pour aligner les décisions techniques.

## Objectif

Produire le document d'architecture Epic 6 décrivant les choix techniques retenus pour chaque axe : secrets management, gestion mémoire Angular, atomicité transactions, configuration Docker/Nginx.

## Critères d'acceptation

- [ ] Fichier `tickets/Epic 6/ARCHITECTURE-SECURITE-QUALITE.md` créé
- [ ] Décisions documentées : approche `takeUntilDestroyed`, stratégie atomicité fichier+DB, pattern signals vs sessionStorage
- [ ] Tableau des risques associés à chaque correctif
- [ ] Diagramme flux token refresh corrigé (avant/après)

## Definition of Done

- Document créé et relu
- Aucune décision ambiguë laissée ouverte

## Fichiers impactés

- `tickets/Epic 6/ARCHITECTURE-SECURITE-QUALITE.md` (créer)
