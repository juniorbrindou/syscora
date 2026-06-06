# TICKET-044 — Page admin paramètres société

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P1 |
| **Statut** | ouvert |
| **Module** | Paramétrage |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [Epic 1/028](../Epic 1/TICKET-028-parametres-societe.md) (API backend) |

## Contexte

L'API `GET/PUT /api/parametres-societe` existe (modèle singleton `ParametresSociete`, migration, tests pytest). Les PDF et documents utilisent encore en partie les variables d'environnement `SOCIETE_*`. Aucune page frontend n permet à l'admin de modifier nom, adresse, SIRET, TVA intracom et logo.

## Objectif

Créer une page Angular **Paramétrage → Paramètres société** avec formulaire de saisie, validation basique et retour utilisateur (succès / erreur).

## Critères d'acceptation

- [ ] Route `/parametres-societe` (ou équivalent) protégée admin
- [ ] Champs éditables : nom, adresse (multiligne), SIRET, TVA intracom, logo URL (optionnel)
- [ ] Chargement des valeurs actuelles au montage
- [ ] Bouton enregistrer avec feedback visuel
- [ ] Style cohérent avec les autres pages paramétrage (périodes, users)
- [ ] Gestion erreurs API via `getApiErrorMessage`

## Definition of Done

- Page fonctionnelle en local avec admin@syscora.com
- Build frontend sans erreur

## Fichiers impactés

- `frontend/src/app/pages/parametres-societe/` (nouveau)
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/layout/` (si breadcrumb)
