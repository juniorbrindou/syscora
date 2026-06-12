"""Création et suppression des écritures Grand Livre liées aux factures et avoirs."""
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

import models
from gl_validation import assert_ecriture_equilibree
from periode_service import assert_date_ecriture_autorisee
from services.facturation_validation import verifier_prerequis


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

    journal, compte_tiers, compte_tva, compte_produit = verifier_prerequis(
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

    journal, compte_tiers, compte_tva, compte_produit = verifier_prerequis(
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
