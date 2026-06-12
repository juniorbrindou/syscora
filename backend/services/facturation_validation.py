"""Résolution des comptes GL et validation des prérequis comptables pour la facturation."""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

import models
from plan_compte_service import get_active_plan, get_compte


def _resoudre_compte_tiers(db: Session, tiers: models.Tiers, type_facture: str) -> models.CompteGeneral | None:
    plan = get_active_plan(db)
    if type_facture == "VENTE":
        compte_id = tiers.compte_auxiliaire_id or tiers.compte_client_id
        collectif = get_compte(
            db,
            models.PlanCompteRole.CLIENT_COLLECTIF,
            plan=plan,
            required=False,
        )
    else:
        compte_id = tiers.compte_auxiliaire_id or tiers.compte_fournisseur_id
        collectif = get_compte(
            db,
            models.PlanCompteRole.FOURNISSEUR_COLLECTIF,
            plan=plan,
            required=False,
        )

    if compte_id:
        compte = db.query(models.CompteGeneral).filter(
            models.CompteGeneral.id == compte_id,
            models.CompteGeneral.chart_of_accounts == plan.value,
        ).first()
        if compte and compte.is_active:
            return compte

    return collectif


def _resoudre_compte_charge_ou_produit(
    db: Session,
    plan: models.PlanComptable,
    type_facture: str,
) -> models.CompteGeneral | None:
    if type_facture == "VENTE":
        classe_numero = 7
        expected_type = models.TypeCompteGeneral.PRODUIT
    else:
        classe_numero = 6
        expected_type = models.TypeCompteGeneral.CHARGE
    return (
        db.query(models.CompteGeneral)
        .join(models.ClasseComptable, models.CompteGeneral.classe_id == models.ClasseComptable.id)
        .filter(
            models.CompteGeneral.chart_of_accounts == plan.value,
            models.CompteGeneral.type == expected_type,
            models.CompteGeneral.is_active == True,  # noqa: E712
            models.ClasseComptable.numero == classe_numero,
        )
        .order_by(models.CompteGeneral.numero)
        .first()
    )


def verifier_prerequis(
    db: Session,
    journal_code: str,
    type_facture: str,
    tiers: models.Tiers,
) -> tuple[models.Journal, models.CompteGeneral, models.CompteGeneral, models.CompteGeneral]:
    manquants: list[str] = []
    plan = get_active_plan(db)

    journal = db.query(models.Journal).filter(models.Journal.code == journal_code).first()
    if not journal:
        manquants.append(f"Journal « {journal_code} »")

    compte_tiers = _resoudre_compte_tiers(db, tiers, type_facture)
    if not compte_tiers:
        role = "CLIENT_COLLECTIF" if type_facture == "VENTE" else "FOURNISSEUR_COLLECTIF"
        manquants.append(f"Compte tiers pour rôle « {role} » (ou auxiliaire tiers)")

    compte_tva = get_compte(
        db,
        models.PlanCompteRole.TVA_COLLECTEE if type_facture == "VENTE" else models.PlanCompteRole.TVA_DEDUCTIBLE,
        plan=plan,
        required=False,
    )
    if not compte_tva:
        role = "TVA_COLLECTEE" if type_facture == "VENTE" else "TVA_DEDUCTIBLE"
        manquants.append(f"Compte TVA pour rôle « {role} »")

    compte_produit = _resoudre_compte_charge_ou_produit(db, plan, type_facture)
    if not compte_produit:
        cle = "produit (classe 7)" if type_facture == "VENTE" else "charge (classe 6)"
        manquants.append(f"Compte {cle} actif")

    if manquants:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "Configuration comptable incomplète pour l'émission de la facture",
                "manquants": manquants,
            },
        )

    return journal, compte_tiers, compte_tva, compte_produit
