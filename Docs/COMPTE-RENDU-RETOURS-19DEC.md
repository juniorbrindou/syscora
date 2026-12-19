# Retours du 19 déc. — compte rendu point par point

Branche `fix/retours-19dec` (poussée, **non fusionnée, non déployée**). Aucune donnée de production modifiée.
Tests : pytest complet vert · Vitest 50/50 · Playwright 89 passés, 3 ignorés, 0 échec · build production OK.
Tests de non-régression : `backend/tests/test_retours_19dec.py` (un test par point) et `frontend/e2e/retours-19dec.spec.ts`.

| # | Point | État | Commit | Test |
|---|---|---|---|---|
| 1 | Compte bancaire : liste « Compte GL » vide | Corrigé | b6f10a5 | `test_1_comptes_classe_5_du_plan_actif`, e2e « 1 · trésorerie » |
| 2 | Rapprochement : 0 suggestion (banque liée au 512000, écritures au 521) | Corrigé dans le code ; **données non réparées** | b6f10a5 | `test_2_rapprochement_suit_le_plan_actif` |
| 3 | Répartir : fenêtre sous le voile | Corrigé | 79682a9 | e2e « 3 · … Répartir » (bureau et 375 px) |
| 4 | Rapports analytiques : CR faux, faux déséquilibre | Corrigé ; données de démo à régénérer | 79682a9 | `test_4_pnl_analytique_net_signe` |
| 5 | Tableau de bord, vue Année : graphique vide, sélecteur disparu | Corrigé | 0640304 | e2e « 5 · tableau de bord » |
| 6 | Suivi budgétaire : réalisé à 0 | Corrigé | 0640304 | `test_6_budget_ancien_plan_realise_sur_plan_actif` |
| 7 | Grand livre : annulée « Active », page 2 répétée | Corrigé | d17395b | `test_7_annulation_signalee_et_pagination_sans_doublon` |
| 8 | Factures : brouillon non modifiable/supprimable/téléchargeable | Corrigé ; les 20 brouillons ne sont pas un défaut de code | 8ff51f5 | 2 tests `test_8_*`, e2e « 8 · factures » |
| 9 | Devis : fournisseurs dans la liste des clients | Corrigé | 48f19d5 | `test_9_filtre_role_client` |
| 10 | Paramètres société : Enregistrer grisé, adresse de Paris | Corrigé pour le blocage ; **adresse en base non modifiée** | 48f19d5 | e2e « 10 · paramètres » |
| 11 | Simuler : 0 éligible, pas de bouton Fermer | Bouton corrigé ; 0 éligible expliqué, pas « corrigé » | ff037fb | `test_11_simulation_vide_expliquee`, e2e « 11 · règles » |

## Détail

1. `GET /api/pcg/comptes` accepte `prefixe` ; l'écran demandait `search=512`, qui ne trouve rien sous SYSCOHADA (521).
2. Le rapprochement cherchait les écritures sur le compte banque du plan *du compte bancaire* (PCG, 512000) au lieu du plan actif (`matching_service.compte_gl_cible`). Les comptes BNP-01 et QNT-01 restent liés au 512000 en base : sans conséquence pour le rapprochement désormais, mais à relier si on veut un affichage cohérent.
3. `ecritures.css` n'avait aucun style pour `.modal-backdrop` / `.modal-card` : la carte tombait en bas de page, sous le voile.
4. Le CR écrêtait à 0 les mouvements de sens inverse au type du compte (charge créditée, produit débité) ; il calcule maintenant le net signé. La balance analytique n'affiche plus « Déséquilibre » : en analytique, charges au débit et produits au crédit ne s'équilibrent jamais, l'écart est le résultat. Colonnes renommées « Résultat » (CR) et « Solde D − C » (balance) pour lever l'ambiguïté de signe. Le générateur de démo choisissait le sens au hasard : corrigé, mais les 130+ écritures déjà en production gardent leurs sens aléatoires (les totaux sont désormais justes, pas réalistes).
5. Une courbe à un ou deux points (une seule année de données) est invisible : la vue Année passe en colonnes. Le sélecteur reste affiché, désactivé.
6. Le budget visait 701000/601000 (PCG) alors que le grand livre est en SYSCOHADA (701/601) : le réalisé est cherché par radical de numéro dans le plan actif (`budget_service.realise_compte`).
7. L'API renvoie `annulee_par` et `est_annulation` ; l'écran affiche « Annulée » / « Annulation » et masque Modifier, Annuler, Supprimer. Tri secondaire par `id` pour la pagination. La double annulation était déjà refusée par l'API (400). Le doublon de la page 2 n'a pas pu être reproduit en test (SQLite trie de façon stable) : le tri déterministe est la correction de la cause probable.
8. Nouveaux `PUT` et `DELETE /api/factures/{id}` réservés au statut BROUILLON (les pièces jointes sont supprimées avec). Le PDF d'un brouillon est autorisé, titre « BROUILLON (sans valeur comptable) ». Écran : boutons Modifier et Supprimer. Les 20 brouillons F-VTE-2026-0216 à 0235 ont été créés le 19/12 à 06:00 par le planificateur de factures récurrentes à partir des 320 récurrentes de démo ; ce n'est pas un défaut de code.
9. `GET /api/tiers?role=CLIENT` inclut les tiers « les deux ». Limite connue : le formulaire de facture n'est pas modifié.
10. Seuls le nom et l'adresse conditionnent l'enregistrement ; RCCM / compte contribuable manquants sont signalés sans bloquer. L'adresse par défaut de Paris est retirée du code (PDF). L'adresse déjà en base pour Boro SAS vient du seed historique : à saisir dans l'écran, désormais possible.
11. La fenêtre Simuler a un bouton Fermer permanent et une croix. Le « 0 éligible » est exact : la règle vise les comptes *analytiques* dont le code commence par « 613 », sans écriture non ventilée. La simulation dit maintenant pourquoi (préfixe sans compte, déjà ventilées, hors période).

## Non fait / à décider

- Aucune donnée de production touchée : liens des banques vers le 521, sens des écritures analytiques, adresse de Boro SAS.
- Tableau de bord, 375 px et écrans non vus avec une vraie session de production.
