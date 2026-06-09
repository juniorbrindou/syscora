# TICKET-120 — Service clôture automatique (résultat + report à nouveau)

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 2 — Backend clôture |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Backend / Service |
| **Effort estimé** | L |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-09 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-09 |
| **Dépendances** | 119 |

## Contexte

La clôture d'exercice est un processus comptable critique : elle génère les écritures de résultat (solde des comptes de charges et produits vers le compte de résultat net), puis les écritures de report à nouveau (reprise des soldes des comptes de bilan sur l'exercice suivant). Une simulation sans persistance doit être disponible avant l'exécution réelle.

## Objectif

Créer `backend/cloture_service.py` implémentant la logique complète de clôture d'exercice.

## Critères d'acceptation

- [ ] Fichier `backend/cloture_service.py` créé avec les fonctions suivantes :

### `preview_cloture(db, tenant_id, exercice_id) → PreviewClotureResponse`
- Calcule résultat_net = Σ produits (classe 7xx) - Σ charges (classe 6xx) sur l'exercice
- Compte le nombre d'écritures impactées par classe
- Retourne warnings si : exercice déjà clos, périodes non closes, écritures en brouillon
- **Aucune écriture n'est persistée**

### `executer_cloture(db, tenant_id, exercice_id, current_user) → ExerciceComptable`

**Étape 1 — Vérifications préalables (lever HTTPException si KO)**
- Exercice existe et statut = OUVERT
- Toutes les `PeriodeComptable` de l'exercice (date_debut..date_fin) sont au statut CLOSE
- Aucune `EcritureGrandLivre` en statut BROUILLON sur la période

**Étape 2 — Passer l'exercice à EN_COURS_CLOTURE**

**Étape 3 — Créer le journal CLOTURE s'il n'existe pas**
- `Journal(code="CLOTURE", nom="Journal de clôture", type="CLOTURE")`

**Étape 4 — Générer les écritures de résultat**
- Récupérer tous les `CompteGeneral` de classe 6 (charges) et classe 7 (produits)
- Pour chaque compte : calculer le solde (Σ DEBIT - Σ CREDIT sur `LigneEcriture`)
- Si solde ≠ 0 : créer une `EcritureGrandLivre` + 2 `LigneEcriture` dans le journal CLOTURE :
  - Ligne 1 : sens inverse pour solder le compte (ex. compte 601xxx CREDIT si solde débiteur)
  - Ligne 2 : contrepartie sur compte `120000` (bénéfice) ou `129000` (perte)
- Les écritures sont créées avec `is_locked=True` (immuables)

**Étape 5 — Créer le journal AN (À-Nouveaux) s'il n'existe pas**
- `Journal(code="AN", nom="À-Nouveaux", type="AN")`

**Étape 6 — Générer les écritures de report à nouveau**
- Récupérer tous les `CompteGeneral` de classe 1 à 5 (sauf 12x — résultat soldé à l'étape 4)
- Pour chaque compte avec solde ≠ 0 : créer une écriture d'ouverture dans le journal AN
  - Date : premier jour de l'exercice N+1
  - Libellé : `"Report à nouveau {annee}"`
  - `is_locked=True`

**Étape 7 — Mettre à jour ExerciceComptable**
- `statut = CLOS`
- `date_cloture = now()`
- `clos_par_id = current_user.id`
- `resultat_net = montant calculé`
- `ecritures_resultat_generees = True`
- `report_a_nouveau_genere = True`

**Étape 8 — Verrouiller les périodes de l'exercice**
- Toutes les `PeriodeComptable` de l'exercice passent à `is_locked=True` (colonne à ajouter si absente)

**Étape 9 — Audit**
- `log_audit(db, "CREATE", "exercice_cloture", exercice_id, current_user.id, {...})`

### `annuler_cloture_en_cours(db, tenant_id, exercice_id, current_user)`
- Uniquement si `statut == EN_COURS_CLOTURE`
- Supprime les écritures générées dans les journaux CLOTURE et AN pour cet exercice
- Remet `statut = OUVERT`
- Interdit si `statut == CLOS`

- [ ] Gestion transactionnelle : toute la clôture dans une transaction SQLAlchemy ; rollback si erreur
- [ ] Arrondi : les montants des écritures de clôture sont à 2 décimales
- [ ] `pytest backend/tests/test_cloture_service.py` couvre :
  - Preview sans données (résultat = 0)
  - Preview avec charges et produits
  - Exécution complète sur exercice valide
  - Refus si période non close
  - Refus si exercice déjà clos
  - Annulation EN_COURS_CLOTURE

## Definition of Done

- Service complet + tests unitaires verts
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `backend/cloture_service.py` (nouveau)
- `backend/tests/test_cloture_service.py` (nouveau)
- `backend/models.py` (ajout `is_locked` sur `PeriodeComptable` si absent)
