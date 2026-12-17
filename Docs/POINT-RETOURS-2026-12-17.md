# Point sur les 7 retours du 17 déc. 2026

Branche `fix/retours-test-17-dec` (commit `0b0df20`), **non poussée, non déployée**. Aucune donnée de production modifiée.

Tests : pytest 373 réussis / 3 en échec (les mêmes 3 qu'avant les changements : `test_seeders` ×2 en run complet, `test_tenant_isolation` qui exige PostgreSQL) ; Vitest 26/26 ; build Angular OK ; API vérifiée à la main sur une base PostgreSQL jetable (supprimée). **Rien n'a été vu dans un navigateur** : aucun rendu d'écran, ni contrôle à 375 px, n'a été fait.

| # | Statut | Cause / correction | Vérifié par |
|---|---|---|---|
| 1 | Corrigé | Valeurs par défaut du formulaire (`login.ts`) → champs vides | build |
| 2 | Corrigé | Bilan : classait tout en actif/passif selon le type du compte, sans résultat ni sens du solde, tous plans mélangés. Maintenant : solde débiteur → actif, créditeur → passif, résultat de l'exercice ajouté, plan actif seul | pytest + API (actif = passif) |
| 3 | Corrigé | Le dashboard lisait les écritures analytiques, la balance le grand livre. KPI et évolution lisent désormais le grand livre (exercice civil) | pytest + API (mêmes totaux) |
| 4 | Corrigé | `getTiers(0, 500)` alors que l'API plafonne à 200 → 422 → tout le `forkJoin` échouait, donc plus de taux de TVA. Limite ramenée à 200 (factures, devis, récurrentes) ; taux normal (le plus élevé) par défaut sur les lignes, au lieu de « rien » → 0 % | Vitest + build (pas vu à l'écran) |
| 5 | Corrigé pour les nouveaux tenants | SYSCOHADA par défaut, TVA 0/9/18 %, FCFA sans décimales (`/api/parametres-societe/contexte`, pipe `montant`), société avec RCCM + compte contribuable (pays/devise), PDF, relances, FEC, paiements adaptés | pytest + API |
| 6 | Corrigé | Le bouton affichait du code : l'apostrophe de « Enregistrer l'écriture » cassait le gabarit. Ajout Modifier / Annuler (contre-passation, original conservé) / Supprimer ; refus si verrouillée, lettrée ou issue d'une facture/avoir/paiement | pytest + API ; bouton vu dans le bundle compilé |
| 7 | Corrigé sauf graphique | Format `202 500,00` (locale fr) ; balance au 31/12 ; libellé 601000 : écart entre compte analytique et plan, script d'alignement fourni. Graphique « Évolution » : il lisait l'analytique, il lit maintenant le grand livre, **cause du vide non confirmée à l'écran** | pytest + API |

## À décider / à faire pour la production (rien n'a été lancé)

1. Migration `0019_societe_ohada_devise` (colonnes RCCM, compte contribuable, pays, devise ; SIRET/TVA UE facultatifs).
2. Le tenant existant reste en PCG/EUR tant qu'on ne le bascule pas : `python scripts/passer_en_ohada.py` (simulation par défaut, `--apply`, `--plan`). Ajoute les taux 9/18 % sans supprimer les anciens.
3. `python scripts/aligner_libelles_comptes.py` (simulation par défaut) pour les 5 libellés analytiques qui diffèrent du plan (601000, 604000, 623000, 626000, 627000).
4. L'écriture test « TEST Claude » (1 €, journal OD) reste en base : à supprimer depuis le grand livre une fois déployé.
5. Données de démo : désormais seedées uniquement pour le PCG (le jeu est écrit en comptes français).

## Réserves

- Factur-X reste en EUR (norme EN 16931) ; non traité.
- Migrations : aucune ne crée `lignes_ecriture.lettre` (le modèle l'a) → `alembic upgrade head` seul ne suffit pas pour une base neuve, constaté sur la base jetable. Antérieur à ces changements.
- En local, la base du port 5434 est très probablement celle de la production : le mot de passe admin y a été réinitialisé (`test1234!`) et l'enum `roleenum` renommé en minuscules plus tôt dans cette session, à votre demande. Pensez à changer ce mot de passe.
