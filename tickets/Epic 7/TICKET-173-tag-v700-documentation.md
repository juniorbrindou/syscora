# TICKET-173 — Tag v7.0.0 & documentation finale

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Release |
| **Priorité** | P3 |
| **Statut** | ouvert |
| **Module** | Release |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 171, 172 |

## Contexte

Clôture de l'Epic 7 selon le rituel des releases précédentes (v1 → v6) : documentation, statuts, changelog, tag.

## Objectif

Publier la release v7.0.0 avec toute la documentation à jour.

## Checklist release

- [ ] `tickets/STATUS.md` : Epic 7 — 18/18 livrés, section « Prochain ticket » mise à jour
- [ ] `tickets/Epic 7/README.md` : compteur final + date
- [ ] `tickets/PHASES.md` : chaîne de migrations étendue (`0013` → `0017`)
- [ ] `CLAUDE.md` : ligne roadmap `| **Epic 7 — Cycle de vente & facturation électronique** | v7.0.0 | ✅ Livré (156–173) |` + livrables clés
- [ ] `Docs/CHANGELOG-v7.md` : notes de release complètes (5 blocs, stats)
- [ ] `Docs/GUIDE-CYCLE-VENTE.md` : guide utilisateur (devis → facture, récurrence, Factur-X et champs légaux requis)
- [ ] Vérification finale : `pytest` vert, `npm run build` + `npm test` verts, `docker-compose up` sain (healthchecks OK)
- [ ] Commit de release + tag `v7.0.0`

## Critères d'acceptation

- [ ] Tag `v7.0.0` posé sur le commit de release
- [ ] Toute la documentation cohérente (aucun statut « ouvert » restant dans l'Epic 7)

## Definition of Done

- `git tag` liste v7.0.0 ; repo propre ; documentation navigable

## Fichiers impactés

- `tickets/STATUS.md`
- `tickets/Epic 7/README.md`
- `tickets/PHASES.md`
- `CLAUDE.md`
- `Docs/CHANGELOG-v7.md` (créer)
- `Docs/GUIDE-CYCLE-VENTE.md` (créer)
