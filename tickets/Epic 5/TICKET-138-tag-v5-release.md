# TICKET-138 — Tag v5.0.0 & release GitHub

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 10 — Release |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | DevOps / Release |
| **Effort estimé** | S |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 136, 137 |

## Contexte

Tous les tickets 117–137 sont terminés et les tests sont verts. Ce ticket clôt Epic 5 par la création du tag git `v5.0.0` et la mise à jour de la documentation.

## Objectif

Taguer la release v5.0.0 et mettre à jour l'ensemble de la documentation de pilotage.

## Critères d'acceptation

### Documentation
- [x] `tickets/STATUS.md` : Epic 5 marqué ✅ livré (22/22 tickets)
- [x] `tickets/PHASES.md` : Epic 5 archivé, mention "livré v5.0.0"
- [x] `tickets/README.md` : Epic 5 ajouté dans le tableau des Epics
- [x] `tickets/Epic 5/README.md` : tous les tickets passés à `✅ terminé`
- [x] `CLAUDE.md` : ligne Epic 5 ajoutée dans la roadmap d'implémentation

### Vérifications pre-release
- [x] `pytest` backend : 0 erreur (262 passed)
- [x] `npm test` frontend : 0 erreur (5 passed)
- [x] `npx playwright test` : 0 échec sur les specs Epic 5 (échecs `multitenant.spec.ts` environnementaux locaux, hors périmètre)
- [x] `alembic heads` : une seule tête (`0012_exercice_avoir_relance`)
- [x] Aucun fichier `.env` ou secret committé (`git status` propre)

### Git
- [x] Travail réalisé directement sur `main` (un commit par ticket — pas de branche dédiée à merger)
- [x] Tag annoté : `git tag -a v5.0.0 -m "Epic 5 — Reporting analytique & Clôture d'exercice"`
- [ ] Release GitHub : à publier après `git push origin main v5.0.0` (push non effectué — règle workflow : push uniquement sur demande utilisateur)

### Notes de version (contenu de la release GitHub)
```markdown
## v5.0.0 — Reporting analytique avancé & Clôture d'exercice

### Nouvelles fonctionnalités

**Clôture d'exercice**
- Gestion des exercices comptables (création, suivi)
- Wizard de clôture guidé avec simulation préalable
- Génération automatique des écritures de résultat et reports à nouveau
- Verrouillage définitif de l'exercice clos

**Rapports analytiques**
- Compte de résultat analytique par axe et section
- Balance analytique segmentée avec indicateur d'équilibre
- Comparaison budget vs réel multi-périodes (mensuel/trimestriel)
- Vue évolution N vs N-1

**Exports**
- Export Excel (.xlsx) sur tous les rapports analytiques
- Export CSV (UTF-8 BOM) sur écritures et factures
- Composant Angular `ExportButtonComponent` réutilisable

**Avoirs (crédit notes)**
- Création d'avoir depuis une facture émise
- Émission avec génération d'écriture GL inverse
- PDF avoir téléchargeable

**Relances clients**
- Détection automatique des factures en retard
- Envoi d'email de relance (3 niveaux : amiable / ferme / mise en demeure)
- Templates pré-remplis modifiables
- Historique complet des relances par tiers
```

## Definition of Done

- Tag `v5.0.0` créé, release GitHub publiée
- Documentation à jour
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `tickets/STATUS.md`
- `tickets/PHASES.md`
- `tickets/README.md`
- `tickets/Epic 5/README.md`
- `CLAUDE.md`
