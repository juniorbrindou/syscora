# TICKET-156 — Architecture doc + PRD Epic 7

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Architecture |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Documentation |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | — |

## Contexte

Les Epics 1–6 ont livré un socle comptable mature (GL, analytique, budget, trésorerie, clôture, infra durcie). L'analyse comparative avec le projet de référence (`D:\NetAppli\framework\app\Modules\Accounting`) révèle que la facturation est le domaine avec le plus gros écart fonctionnel : pas de devis, pas de catalogue articles, pas de factures récurrentes, pas de pièces jointes, pas de facturation électronique.

**Contexte réglementaire** : la réforme française de la facturation électronique impose la réception de factures électroniques à toutes les entreprises dès **septembre 2026** et l'émission pour les PME en **septembre 2027**. Le support Factur-X (PDF/A-3 + XML EN 16931) devient une exigence de marché immédiate.

## Objectif

Rédiger le document d'architecture `tickets/Epic 7/ARCHITECTURE-CYCLE-VENTE-EINVOICING.md` couvrant les 5 blocs fonctionnels de l'Epic :

1. **Catalogue articles** — modèle `Article`, lien taux TVA + compte de produit par défaut
2. **Devis** — modèle `Devis`/`LigneDevis`, machine à états (BROUILLON → ENVOYE → ACCEPTE/REFUSE/EXPIRE → CONVERTI), conversion en facture
3. **Factures récurrentes** — modèle `FactureRecurrente`/`LigneFactureRecurrente`, périodicités, scheduler et contrainte multi-workers gunicorn (advisory lock PostgreSQL)
4. **Pièces jointes** — modèle `PieceJointe` polymorphe (FACTURE, ECRITURE_GL, DEVIS, AVOIR), stockage fichiers, sécurité upload/download
5. **Factur-X** — profil EN 16931, génération XML CII, embarquement PDF/A-3, champs légaux requis (SIRET, TVA intracom sur `Tiers`)

## Critères d'acceptation

- [ ] Document d'architecture créé avec schéma de données complet (5 nouvelles tables + colonnes ajoutées)
- [ ] Diagramme de la machine à états devis et du flux devis → facture
- [ ] Stratégie scheduler documentée : APScheduler + advisory lock PostgreSQL (gunicorn 4 workers — un seul doit exécuter le job)
- [ ] Chaîne de migrations planifiée : `0013_articles` → `0014_devis` → `0015_factures_recurrentes` → `0016_pieces_jointes` → `0017_facturx_champs_legaux`
- [ ] Nouvelles permissions listées : `articles.read/write/delete`, `devis.read/write/delete` + matrice rôles (admin, comptable, manager)
- [ ] Choix de la librairie Factur-X justifié (lib `factur-x` Akretion) avec profil cible EN 16931

## Definition of Done

- Document relu et cohérent avec les conventions du projet (ApiResponse[T], standalone components, lazy loading)
- Toutes les décisions structurantes tranchées avant le premier ticket backend

## Fichiers impactés

- `tickets/Epic 7/ARCHITECTURE-CYCLE-VENTE-EINVOICING.md` (créer)
