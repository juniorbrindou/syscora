# TICKET-047 — Vérifier PDF lit paramètres BDD

| Champ | Valeur |
|---|---|
| **Epic** | 2 — Complétion produit post-MVP |
| **Version cible** | v2.0.0 |
| **Phase** | epic2 |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Facturation / PDF |
| **Effort estimé** | S |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | [Epic 1/028](../Epic 1/TICKET-028-parametres-societe.md) · [TICKET-045](./TICKET-045-api-service-parametres-societe.md) |

## Contexte

Le ticket Epic 1 **028** prévoyait que le service PDF lise la BDD en priorité avec fallback env. Il faut vérifier l'implémentation actuelle dans `pdf_service.py` / `generate_facture_pdf` et compléter si nécessaire.

## Objectif

Garantir que l'export PDF facture affiche les paramètres société persistés en base après modification via l'UI admin.

## Critères d'acceptation

- [ ] Audit code : `generate_facture_pdf` charge `ParametresSociete` id=1 si présent
- [ ] Fallback `SOCIETE_*` env uniquement si BDD vide ou champ null
- [ ] Test pytest : modifier paramètres BDD → PDF contient le nouveau nom/adresse
- [ ] Test manuel : export PDF après PUT `/api/parametres-societe` reflète les changements
- [ ] Logo URL affiché si renseigné (ou documenté comme hors scope image)

## Definition of Done

- Test automatisé vert ; pas de régression export PDF existant (TICKET-001/040)

## Fichiers impactés

- `backend/pdf_service.py` (ou équivalent)
- `backend/router_facturation.py`
- `backend/tests/test_facturation_pdf.py` ou `test_parametres_societe.py`
