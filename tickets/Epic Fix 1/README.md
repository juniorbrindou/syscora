# Epic Fix 1 — Correctifs post-v4.0.0

**Version cible :** `v4.0.x` (patch) · **Statut :** 🔄 backlog actif  
Plan → [STATUS.md](../STATUS.md)

## Principe

- **1 bug = 1 ticket** (numérotation à partir de **116**)
- Tickets **ouverts** à la racine `tickets/TICKET-NNN-*.md` pendant le traitement
- Tickets **terminés** archivés ici dans `Epic Fix 1/`
- Priorité : **P1** (bloquant) · **P2** (gênant) · **P3** (cosmétique)

## Workflow

| Étape | Action |
|---|---|
| Signalement | L'utilisateur décrit le bug → création `TICKET-NNN` |
| Dev | Branche `fix/TICKET-NNN-court-titre` |
| Commit | `fix(module): TICKET-NNN description` |
| Clôture | Archiver dans `Epic Fix 1/` + maj `STATUS.md` |
| Release | Tag `v4.0.x` quand lot de fix livré (ticket dédié en fin d'epic) |

## Index Epic Fix 1

| # | Fichier | Statut |
|---|---|---|
| 116 | [Filtres type factures badges](../TICKET-116-factures-filtres-type-badges.md) | en cours |

> Les liens seront ajoutés au fur et à mesure des tickets créés.

## Conventions ticket Fix

Champs obligatoires dans chaque ticket :

- **Reproduction** : étapes, environnement, données
- **Comportement attendu** vs **observé**
- **Critères d'acceptation** : test manuel ou automatisé qui prouve le fix
- **Régression** : test ajouté si pertinent (pytest / Vitest / E2E ciblé)
