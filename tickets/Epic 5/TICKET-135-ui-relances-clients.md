# TICKET-135 — UI relances clients : envoi + historique

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 9 — Frontend relances |
| **Priorité** | P2 |
| **Statut** | terminé |
| **Module** | Frontend / UI |
| **Effort estimé** | M |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 127, 134 |

## Contexte

Le service de relances backend (ticket 127) est en place. Ce ticket crée l'UI permettant au comptable de voir les factures en retard, d'envoyer des relances par email avec les templates pré-remplis, et de consulter l'historique des relances par tiers.

## Objectif

Créer la page `/relances` et intégrer l'envoi de relance depuis la page `/factures`.

## Critères d'acceptation

### Interfaces TS dans `models/index.ts`
- [x] `RelanceClient`, `RelanceCanal`, `RelanceStatut`, `FactureRetardInfo`, `TemplateRelance`
- [x] Méthodes dans `api.service.ts` :
  - `getFacturesEnRetard(joursRetard?)`, `envoyerRelance(data)`, `getRelances(params?)`, `getTemplatesRelance()`, `getRelancesParTiers(tiersId)`

### Page `/relances`
- [x] Route lazy-loadée dans `app.routes.ts`
- [x] Lien sidebar (section Facturation)
- [x] Deux onglets : "Factures en retard" et "Historique relances"

**Onglet "Factures en retard"**
- Filtre : "En retard depuis X jours" (input nombre, défaut 0)
- Tableau : Tiers, Facture, Montant TTC, Date échéance, Jours de retard, Nb relances, Actions
- Tri par défaut : jours de retard décroissant
- Badge "Niveau suggéré" (1, 2 ou 3) selon nb_relances_anterieures
- Bouton "Relancer" par ligne → ouvre la modale d'envoi
- Bouton "Tout relancer" (sélection multiple) → modale de confirmation en batch

**Modale d'envoi de relance**
- En-tête : infos de la facture (numéro, tiers, montant, jours de retard)
- Niveau sélectionné (radio, pré-rempli au niveau suggéré)
- Champ email destinataire (pré-rempli depuis le tiers, modifiable)
- Champ Objet (pré-rempli depuis le template du niveau, modifiable)
- Zone Corps (textarea, pré-rempli depuis le template, modifiable)
- Bouton "Charger template" si l'utilisateur veut réinitialiser
- Bouton "Envoyer" → spinner → toast succès/erreur

**Onglet "Historique relances"**
- Tableau : Date, Tiers, Facture, Niveau, Canal, Statut (badge), Objet email
- Badges statut : ENVOYEE (vert), ECHEC (rouge), IGNOREE (gris)
- Filtres : tiers, statut, niveau, période
- Clic sur une ligne → détail (objet + corps complet dans une modale)

### Intégration dans `/factures`
- [x] Sur chaque facture EMISE avec `date_echeance` dépassée : badge "En retard" (rouge) + bouton "Relancer" (→ `/relances`)
- [x] Historique par tiers : couvert par l'onglet « Historique relances » avec filtre tiers (pas de fiche tiers dédiée dans l'app)

- [x] Responsive (tablette minimum)
- [x] Si email SMTP non configuré : bouton désactivé avec info-bulle "Configurez le serveur email dans Paramètres" + bandeau d'avertissement

## Definition of Done

- Envoi de relance fonctionnel de bout en bout, historique visible
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/pages/relances/relances.ts` (nouveau)
- `frontend/src/app/pages/relances/relances.html` (nouveau)
- `frontend/src/app/pages/relances/relances.css` (nouveau)
- `frontend/src/app/pages/factures/factures.ts` (badge retard + bouton relancer)
- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
- `frontend/src/app/app.routes.ts`
- `frontend/src/app/layout/shell.ts`
