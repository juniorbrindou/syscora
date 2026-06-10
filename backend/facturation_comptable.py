"""Génération et annulation des écritures GL liées aux factures."""
import os
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

import models
from gl_validation import assert_ecriture_equilibree
from plan_compte_service import get_active_plan, get_chart_registry, get_compte
from periode_service import assert_date_ecriture_autorisee

AUTO_CREATE_AUXILIAIRE = os.getenv("AUTO_CREATE_AUXILIAIRE", "true").lower() in ("1", "true", "yes")

def _classe_tiers(db: Session, plan: models.PlanComptable) -> models.ClasseComptable | None:
    return (
        db.query(models.ClasseComptable)
        .filter(
            models.ClasseComptable.numero == 4,
            models.ClasseComptable.chart_of_accounts == plan.value,
        )
        .order_by(models.ClasseComptable.id)
        .first()
    )


def _numero_auxiliaire(plan: models.PlanComptable, collectif: str, tiers_id: int, db: Session) -> str:
    base = collectif.rstrip("0") or collectif
    if plan == models.PlanComptable.PCG:
        prefix = base[:3]
        return f"{prefix}{tiers_id:04d}"

    registry = get_chart_registry(db, plan=plan)
    max_len = 4
    if registry and registry.numero_pattern.endswith("{6}$"):
        max_len = 6
    if len(base) >= max_len:
        return base[:max_len]
    free = max_len - len(base)
    suffix = str(tiers_id).zfill(free)[-free:]
    return f"{base}{suffix}"


def creer_comptes_auxiliaires_tiers(db: Session, tiers: models.Tiers) -> None:
    """Crée un sous-compte tiers sur le collectif du plan actif."""
    if not AUTO_CREATE_AUXILIAIRE:
        return

    plan = get_active_plan(db)
    classe = _classe_tiers(db, plan)
    if not classe:
        return

    compte_collectif_client = get_compte(
        db, models.PlanCompteRole.CLIENT_COLLECTIF, plan=plan, required=False
    )
    compte_collectif_fournisseur = get_compte(
        db, models.PlanCompteRole.FOURNISSEUR_COLLECTIF, plan=plan, required=False
    )

    if tiers.type in (models.TypeTiers.CLIENT, models.TypeTiers.LES_DEUX) and not tiers.compte_client_id:
        numero = _numero_auxiliaire(
            plan,
            (compte_collectif_client.numero if compte_collectif_client else "411"),
            tiers.id,
            db,
        )
        if not db.query(models.CompteGeneral).filter(
            models.CompteGeneral.numero == numero,
            models.CompteGeneral.chart_of_accounts == plan.value,
        ).first():
            compte = models.CompteGeneral(
                numero=numero,
                libelle=f"Client {tiers.raison_sociale}",
                type=models.TypeCompteGeneral.ACTIF,
                classe_id=classe.id,
                chart_of_accounts=plan.value,
                parent_id=(compte_collectif_client.id if compte_collectif_client else None),
                niveau=4,
                allow_manual_entry=True,
            )
            db.add(compte)
            db.flush()
            tiers.compte_client_id = compte.id
            if tiers.type == models.TypeTiers.CLIENT:
                tiers.compte_auxiliaire_id = compte.id

    if tiers.type in (models.TypeTiers.FOURNISSEUR, models.TypeTiers.LES_DEUX) and not tiers.compte_fournisseur_id:
        numero = _numero_auxiliaire(
            plan,
            (compte_collectif_fournisseur.numero if compte_collectif_fournisseur else "401"),
            tiers.id,
            db,
        )
        if not db.query(models.CompteGeneral).filter(
            models.CompteGeneral.numero == numero,
            models.CompteGeneral.chart_of_accounts == plan.value,
        ).first():
            compte = models.CompteGeneral(
                numero=numero,
                libelle=f"Fournisseur {tiers.raison_sociale}",
                type=models.TypeCompteGeneral.PASSIF,
                classe_id=classe.id,
                chart_of_accounts=plan.value,
                parent_id=(compte_collectif_fournisseur.id if compte_collectif_fournisseur else None),
                niveau=4,
                allow_manual_entry=True,
            )
            db.add(compte)
            db.flush()
            tiers.compte_fournisseur_id = compte.id
            if tiers.type == models.TypeTiers.FOURNISSEUR:
                tiers.compte_auxiliaire_id = compte.id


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


def _verifier_prerequis(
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


def generer_ecritures_comptables(
    db: Session,
    facture: models.Facture,
    user: models.User,
) -> models.EcritureGrandLivre:
    """
    Génère l'écriture GL à l'émission d'une facture.

    Vente : Débit client / Crédit produit + TVA collectée
    Achat : Débit charge + TVA déductible / Crédit fournisseur
    """
    assert_date_ecriture_autorisee(db, facture.date_facture)

    journal_code = "VTE" if facture.type == "VENTE" else "ACH"
    tiers = db.query(models.Tiers).filter(models.Tiers.id == facture.tiers_id).first()
    if not tiers:
        raise HTTPException(status_code=404, detail="Tiers introuvable")

    journal, compte_tiers, compte_tva, compte_produit = _verifier_prerequis(
        db, journal_code, facture.type, tiers
    )

    reference = f"GL-{journal_code}-{facture.numero}"

    ecriture = models.EcritureGrandLivre(
        reference=reference,
        date_ecriture=facture.date_facture,
        libelle=f"Facture {facture.numero}",
        journal_id=journal.id,
        user_id=user.id,
    )
    db.add(ecriture)
    db.flush()

    lignes: list[models.LigneEcriture] = []
    if facture.type == "VENTE":
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_tiers.id,
            libelle=f"Facture {facture.numero} — Client",
            debit=facture.total_ttc,
            credit=Decimal("0"),
        ))
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_produit.id,
            libelle=f"Facture {facture.numero} — Prestation HT",
            debit=Decimal("0"),
            credit=facture.total_ht,
        ))
        if facture.total_tva > 0:
            lignes.append(models.LigneEcriture(
                ecriture_id=ecriture.id,
                compte_id=compte_tva.id,
                libelle=f"Facture {facture.numero} — TVA collectée",
                debit=Decimal("0"),
                credit=facture.total_tva,
            ))
    else:
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_produit.id,
            libelle=f"Facture {facture.numero} — Charge HT",
            debit=facture.total_ht,
            credit=Decimal("0"),
        ))
        if facture.total_tva > 0:
            lignes.append(models.LigneEcriture(
                ecriture_id=ecriture.id,
                compte_id=compte_tva.id,
                libelle=f"Facture {facture.numero} — TVA déductible",
                debit=facture.total_tva,
                credit=Decimal("0"),
            ))
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_tiers.id,
            libelle=f"Facture {facture.numero} — Fournisseur",
            debit=Decimal("0"),
            credit=facture.total_ttc,
        ))

    assert_ecriture_equilibree(lignes)
    for ligne in lignes:
        db.add(ligne)

    facture.ecriture_gl_id = ecriture.id
    db.flush()
    return ecriture


def generer_ecriture_avoir(
    db: Session,
    avoir: "models.Avoir",
    facture: models.Facture,
    user: models.User,
) -> models.EcritureGrandLivre:
    """
    Génère l'écriture GL inverse à l'émission d'un avoir.

    Avoir sur vente : Débit produit + TVA collectée / Crédit client
    Avoir sur achat : Débit fournisseur / Crédit charge + TVA déductible
    """
    assert_date_ecriture_autorisee(db, avoir.date_avoir)

    journal_code = "VTE" if facture.type == "VENTE" else "ACH"
    tiers = db.query(models.Tiers).filter(models.Tiers.id == avoir.tiers_id).first()
    if not tiers:
        raise HTTPException(status_code=404, detail="Tiers introuvable")

    journal, compte_tiers, compte_tva, compte_produit = _verifier_prerequis(
        db, journal_code, facture.type, tiers
    )

    ecriture = models.EcritureGrandLivre(
        reference=f"GL-{journal_code}-{avoir.numero_avoir}",
        date_ecriture=avoir.date_avoir,
        libelle=f"Avoir {avoir.numero_avoir} sur facture {facture.numero}",
        journal_id=journal.id,
        user_id=user.id,
    )
    db.add(ecriture)
    db.flush()

    lignes: list[models.LigneEcriture] = []
    if facture.type == "VENTE":
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_produit.id,
            libelle=f"Avoir {avoir.numero_avoir} — Prestation HT",
            debit=avoir.montant_ht,
            credit=Decimal("0"),
        ))
        if avoir.montant_tva > 0:
            lignes.append(models.LigneEcriture(
                ecriture_id=ecriture.id,
                compte_id=compte_tva.id,
                libelle=f"Avoir {avoir.numero_avoir} — TVA collectée",
                debit=avoir.montant_tva,
                credit=Decimal("0"),
            ))
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_tiers.id,
            libelle=f"Avoir {avoir.numero_avoir} — Client",
            debit=Decimal("0"),
            credit=avoir.montant_ttc,
        ))
    else:
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_tiers.id,
            libelle=f"Avoir {avoir.numero_avoir} — Fournisseur",
            debit=avoir.montant_ttc,
            credit=Decimal("0"),
        ))
        lignes.append(models.LigneEcriture(
            ecriture_id=ecriture.id,
            compte_id=compte_produit.id,
            libelle=f"Avoir {avoir.numero_avoir} — Charge HT",
            debit=Decimal("0"),
            credit=avoir.montant_ht,
        ))
        if avoir.montant_tva > 0:
            lignes.append(models.LigneEcriture(
                ecriture_id=ecriture.id,
                compte_id=compte_tva.id,
                libelle=f"Avoir {avoir.numero_avoir} — TVA déductible",
                debit=Decimal("0"),
                credit=avoir.montant_tva,
            ))

    assert_ecriture_equilibree(lignes)
    for ligne in lignes:
        db.add(ligne)

    avoir.ecriture_gl_id = ecriture.id
    db.flush()
    return ecriture


def supprimer_ecriture_facture(db: Session, facture: models.Facture) -> None:
    """Supprime l'écriture GL liée à une facture si la période n'est pas clôturée."""
    if not facture.ecriture_gl_id:
        return

    ecriture = (
        db.query(models.EcritureGrandLivre)
        .filter(models.EcritureGrandLivre.id == facture.ecriture_gl_id)
        .first()
    )
    if not ecriture:
        facture.ecriture_gl_id = None
        return

    if ecriture.is_locked:
        raise HTTPException(
            status_code=400,
            detail="Impossible d'annuler, période clôturée",
        )

    db.delete(ecriture)
    facture.ecriture_gl_id = None
    db.flush()


def trouver_facture_par_ecriture(db: Session, ecriture_id: int) -> int | None:
    facture = (
        db.query(models.Facture)
        .filter(models.Facture.ecriture_gl_id == ecriture_id)
        .first()
    )
    return facture.id if facture else None
