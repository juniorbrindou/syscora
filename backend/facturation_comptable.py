"""Génération et annulation des écritures GL liées aux factures."""
import os
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

import models
from gl_validation import assert_ecriture_equilibree
from periode_service import assert_date_ecriture_autorisee

AUTO_CREATE_AUXILIAIRE = os.getenv("AUTO_CREATE_AUXILIAIRE", "true").lower() in ("1", "true", "yes")

COMPTES_VENTE = {
    "tiers_collectif": "411000",
    "tva": "445700",
    "produit": "706000",
}
COMPTES_ACHAT = {
    "tiers_collectif": "401000",
    "tva": "445660",
    "charge": "607000",
}


def _classe_tiers(db: Session) -> models.ClasseComptable | None:
    return (
        db.query(models.ClasseComptable)
        .filter(models.ClasseComptable.numero == 4)
        .order_by(models.ClasseComptable.id)
        .first()
    )


def creer_comptes_auxiliaires_tiers(db: Session, tiers: models.Tiers) -> None:
    """Crée les sous-comptes 411xxxx / 401xxxx pour un tiers nouvellement créé."""
    if not AUTO_CREATE_AUXILIAIRE:
        return

    classe = _classe_tiers(db)
    if not classe:
        return

    if tiers.type in (models.TypeTiers.CLIENT, models.TypeTiers.LES_DEUX) and not tiers.compte_client_id:
        numero = f"411{tiers.id:04d}"
        if not db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == numero).first():
            compte = models.CompteGeneral(
                numero=numero,
                libelle=f"Client {tiers.raison_sociale}",
                type=models.TypeCompteGeneral.ACTIF,
                classe_id=classe.id,
            )
            db.add(compte)
            db.flush()
            tiers.compte_client_id = compte.id
            if tiers.type == models.TypeTiers.CLIENT:
                tiers.compte_auxiliaire_id = compte.id

    if tiers.type in (models.TypeTiers.FOURNISSEUR, models.TypeTiers.LES_DEUX) and not tiers.compte_fournisseur_id:
        numero = f"401{tiers.id:04d}"
        if not db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == numero).first():
            compte = models.CompteGeneral(
                numero=numero,
                libelle=f"Fournisseur {tiers.raison_sociale}",
                type=models.TypeCompteGeneral.PASSIF,
                classe_id=classe.id,
            )
            db.add(compte)
            db.flush()
            tiers.compte_fournisseur_id = compte.id
            if tiers.type == models.TypeTiers.FOURNISSEUR:
                tiers.compte_auxiliaire_id = compte.id


def _resoudre_compte_tiers(db: Session, tiers: models.Tiers, type_facture: str) -> models.CompteGeneral | None:
    if type_facture == "VENTE":
        compte_id = tiers.compte_auxiliaire_id or tiers.compte_client_id
        numero_defaut = COMPTES_VENTE["tiers_collectif"]
        type_compte = models.TypeCompteGeneral.ACTIF
    else:
        compte_id = tiers.compte_auxiliaire_id or tiers.compte_fournisseur_id
        numero_defaut = COMPTES_ACHAT["tiers_collectif"]
        type_compte = models.TypeCompteGeneral.PASSIF

    if compte_id:
        compte = db.query(models.CompteGeneral).filter(models.CompteGeneral.id == compte_id).first()
        if compte:
            return compte

    return db.query(models.CompteGeneral).filter(models.CompteGeneral.numero == numero_defaut).first()


def _verifier_prerequis(
    db: Session,
    journal_code: str,
    type_facture: str,
    tiers: models.Tiers,
) -> tuple[models.Journal, models.CompteGeneral, models.CompteGeneral, models.CompteGeneral]:
    manquants: list[str] = []

    journal = db.query(models.Journal).filter(models.Journal.code == journal_code).first()
    if not journal:
        manquants.append(f"Journal « {journal_code} »")

    comptes_cfg = COMPTES_VENTE if type_facture == "VENTE" else COMPTES_ACHAT
    compte_tiers = _resoudre_compte_tiers(db, tiers, type_facture)
    if not compte_tiers:
        manquants.append(f"Compte tiers « {comptes_cfg['tiers_collectif']} » (ou auxiliaire tiers)")

    compte_tva = db.query(models.CompteGeneral).filter(
        models.CompteGeneral.numero == comptes_cfg["tva"]
    ).first()
    if not compte_tva:
        manquants.append(f"Compte TVA « {comptes_cfg['tva']} »")

    compte_produit = db.query(models.CompteGeneral).filter(
        models.CompteGeneral.numero == comptes_cfg["produit" if type_facture == "VENTE" else "charge"]
    ).first()
    if not compte_produit:
        cle = "produit" if type_facture == "VENTE" else "charge"
        manquants.append(f"Compte {cle} « {comptes_cfg[cle]} »")

    if manquants:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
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
