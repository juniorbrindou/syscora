"""Service de clôture d'exercice comptable (TICKET-120)."""
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from audit_service import log_audit
from models import (
    ActionAudit,
    CompteGeneral,
    EcritureGrandLivre,
    ExerciceComptable,
    ExerciceStatut,
    Journal,
    LigneEcriture,
    PeriodeComptable,
    TypeJournal,
    User,
)
from schemas import PreviewClotureResponse


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Comptes de résultat (PCG)
COMPTE_RESULTAT_BENEFICE = "120000"
COMPTE_RESULTAT_PERTE = "129000"


def _get_or_create_journal(db: Session, code: str, libelle: str) -> Journal:
    journal = db.query(Journal).filter(Journal.code == code).first()
    if not journal:
        journal = Journal(
            code=code,
            libelle=libelle,
            type=TypeJournal.OPERATIONS_DIVERSES,
            is_active=True,
        )
        db.add(journal)
        db.flush()
    return journal


def _calcul_soldes_comptes(
    db: Session,
    exercice: ExerciceComptable,
    prefixes: tuple[str, ...],
) -> dict[int, Decimal]:
    """Calcule le solde net (débit - crédit) pour les comptes dont le code commence par les prefixes."""
    # On agrège les lignes d'écriture liées aux écritures GL dans la période de l'exercice
    rows = (
        db.query(
            LigneEcriture.compte_id,
            func.coalesce(func.sum(LigneEcriture.debit), 0).label("total_debit"),
            func.coalesce(func.sum(LigneEcriture.credit), 0).label("total_credit"),
        )
        .join(EcritureGrandLivre, LigneEcriture.ecriture_id == EcritureGrandLivre.id)
        .join(CompteGeneral, LigneEcriture.compte_id == CompteGeneral.id)
        .filter(
            EcritureGrandLivre.date_ecriture >= exercice.date_debut,
            EcritureGrandLivre.date_ecriture <= exercice.date_fin,
        )
        .group_by(LigneEcriture.compte_id)
        .all()
    )

    soldes: dict[int, Decimal] = {}
    for row in rows:
        compte = db.get(CompteGeneral, row.compte_id)
        if compte and any(compte.numero.startswith(p) for p in prefixes):
            solde = Decimal(str(row.total_debit)) - Decimal(str(row.total_credit))
            if solde != 0:
                soldes[row.compte_id] = solde
    return soldes


def preview_cloture(
    db: Session,
    exercice_id: int,
) -> PreviewClotureResponse:
    """Calcule le résultat net de l'exercice sans aucune persistance."""
    exercice = db.get(ExerciceComptable, exercice_id)
    if not exercice:
        raise HTTPException(status_code=404, detail="Exercice introuvable")

    warnings: list[str] = []

    if exercice.statut == ExerciceStatut.CLOS:
        warnings.append("Cet exercice est déjà clos.")

    # Vérifier périodes non closes
    periodes_ouvertes = (
        db.query(PeriodeComptable)
        .filter(
            PeriodeComptable.exercice == exercice.annee,
            PeriodeComptable.is_closed == False,  # noqa: E712
        )
        .all()
    )
    if periodes_ouvertes:
        noms = ", ".join(p.libelle for p in periodes_ouvertes[:3])
        warnings.append(
            f"{len(periodes_ouvertes)} période(s) non close(s) : {noms}"
            + (" …" if len(periodes_ouvertes) > 3 else "")
        )

    # Calcul charges (classe 6) et produits (classe 7)
    soldes_charges = _calcul_soldes_comptes(db, exercice, ("6",))
    soldes_produits = _calcul_soldes_comptes(db, exercice, ("7",))

    total_charges = sum((max(v, Decimal("0")) for v in soldes_charges.values()), Decimal("0"))
    total_produits = sum((max(-v, Decimal("0")) for v in soldes_produits.values()), Decimal("0"))
    resultat_net = total_produits - total_charges

    return PreviewClotureResponse(
        resultat_net=resultat_net.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        total_charges=total_charges.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        total_produits=total_produits.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        nb_ecritures_charges=len(soldes_charges),
        nb_ecritures_produits=len(soldes_produits),
        warnings=warnings,
    )


def executer_cloture(
    db: Session,
    exercice_id: int,
    current_user: User,
) -> ExerciceComptable:
    """Lance la clôture complète de l'exercice (irréversible)."""
    exercice = db.get(ExerciceComptable, exercice_id)
    if not exercice:
        raise HTTPException(status_code=404, detail="Exercice introuvable")

    # — Étape 1 : vérifications préalables —
    if exercice.statut == ExerciceStatut.CLOS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="EXERCICE_DEJA_CLOS",
        )

    periodes_ouvertes = (
        db.query(PeriodeComptable)
        .filter(
            PeriodeComptable.exercice == exercice.annee,
            PeriodeComptable.is_closed == False,  # noqa: E712
        )
        .all()
    )
    if periodes_ouvertes:
        noms = [p.libelle for p in periodes_ouvertes]
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "PERIODES_NON_CLOSES", "periodes": noms},
        )

    # — Étape 2 : passer en cours de clôture —
    exercice.statut = ExerciceStatut.EN_COURS_CLOTURE
    db.flush()

    try:
        # — Étape 3 : journaux —
        journal_cloture = _get_or_create_journal(db, "CLOTURE", "Journal de clôture")
        journal_an = _get_or_create_journal(db, "AN", "À-Nouveaux")

        # — Étape 4 : calcul des soldes —
        soldes_charges = _calcul_soldes_comptes(db, exercice, ("6",))
        soldes_produits = _calcul_soldes_comptes(db, exercice, ("7",))

        total_charges = sum((max(v, Decimal("0")) for v in soldes_charges.values()), Decimal("0"))
        total_produits = sum((max(-v, Decimal("0")) for v in soldes_produits.values()), Decimal("0"))
        resultat_net = total_produits - total_charges

        # Compte de résultat à utiliser
        code_resultat = COMPTE_RESULTAT_BENEFICE if resultat_net >= 0 else COMPTE_RESULTAT_PERTE
        from plan_compte_service import get_compte
        import models as _models
        compte_resultat = get_compte(db, _models.PlanCompteRole.RESULTAT, required=False) or (
            db.query(CompteGeneral)
            .filter(CompteGeneral.numero == code_resultat)
            .first()
        )
        if not compte_resultat:
            raise HTTPException(
                status_code=500,
                detail=f"Compte de résultat {code_resultat} introuvable dans le plan comptable.",
            )

        now = _now()
        ref_prefix = f"CLOT-{exercice.annee}"

        # — Étape 5 : écritures de résultat —
        all_soldes = {**soldes_charges, **soldes_produits}
        if all_soldes:
            ecriture_resultat = EcritureGrandLivre(
                reference=f"{ref_prefix}-RESULTAT",
                date_ecriture=exercice.date_fin,
                libelle=f"Clôture exercice {exercice.annee} — Résultat net",
                journal_id=journal_cloture.id,
                user_id=current_user.id,
                is_locked=True,
            )
            db.add(ecriture_resultat)
            db.flush()

            montant_contrepartie = Decimal("0")
            for compte_id, solde in all_soldes.items():
                if solde == 0:
                    continue
                # Solde débiteur → CREDIT pour solder ; solde créditeur → DEBIT
                ligne = LigneEcriture(
                    ecriture_id=ecriture_resultat.id,
                    compte_id=compte_id,
                    libelle=f"Solde clôture {exercice.annee}",
                    debit=max(-solde, Decimal("0")).quantize(Decimal("0.01")),
                    credit=max(solde, Decimal("0")).quantize(Decimal("0.01")),
                )
                db.add(ligne)
                # Contrepartie résultat (sens inverse du résultat)
                montant_contrepartie += solde

            # Ligne contrepartie sur compte résultat (bénéfice → crédit 120000, perte → débit 129000)
            ligne_res = LigneEcriture(
                ecriture_id=ecriture_resultat.id,
                compte_id=compte_resultat.id,
                libelle=f"Résultat exercice {exercice.annee}",
                debit=max(montant_contrepartie, Decimal("0")).quantize(Decimal("0.01")),
                credit=max(-montant_contrepartie, Decimal("0")).quantize(Decimal("0.01")),
            )
            db.add(ligne_res)

        # — Étape 6 : écritures de report à nouveau (comptes de bilan 1xx–5xx sauf 12x) —
        soldes_bilan = _calcul_soldes_comptes(
            db, exercice, ("1", "2", "3", "4", "5")
        )
        # Exclure les comptes 12x (résultat — qu'on vient de solder)
        soldes_bilan = {
            cid: s for cid, s in soldes_bilan.items()
            if not db.get(CompteGeneral, cid).numero.startswith("12")
        }

        if soldes_bilan:
            # Date d'ouverture N+1 = 1er janvier de l'année suivante
            date_ouverture = datetime(exercice.annee + 1, 1, 1, tzinfo=timezone.utc)
            ecriture_an = EcritureGrandLivre(
                reference=f"AN-{exercice.annee + 1}-001",
                date_ecriture=date_ouverture,
                libelle=f"Report à nouveau {exercice.annee}",
                journal_id=journal_an.id,
                user_id=current_user.id,
                is_locked=True,
            )
            db.add(ecriture_an)
            db.flush()

            for compte_id, solde in soldes_bilan.items():
                if solde == 0:
                    continue
                ligne_an = LigneEcriture(
                    ecriture_id=ecriture_an.id,
                    compte_id=compte_id,
                    libelle=f"Report à nouveau {exercice.annee}",
                    debit=max(solde, Decimal("0")).quantize(Decimal("0.01")),
                    credit=max(-solde, Decimal("0")).quantize(Decimal("0.01")),
                )
                db.add(ligne_an)

        # — Étape 7 : finaliser l'exercice —
        exercice.statut = ExerciceStatut.CLOS
        exercice.date_cloture = now
        exercice.clos_par_id = current_user.id
        exercice.resultat_net = resultat_net.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        exercice.ecritures_resultat_generees = True
        exercice.report_a_nouveau_genere = bool(soldes_bilan)

        # — Étape 8 : audit —
        log_audit(
            db,
            user_id=current_user.id,
            action=ActionAudit.CREATE,
            resource_type="exercice_cloture",
            resource_id=str(exercice.id),
            details=f"Clôture exercice {exercice.annee} — résultat net : {exercice.resultat_net}",
        )

        db.commit()
        db.refresh(exercice)
        return exercice

    except HTTPException:
        db.rollback()
        # Remettre en OUVERT si on a changé le statut
        exercice.statut = ExerciceStatut.OUVERT
        db.commit()
        raise
    except Exception as exc:
        db.rollback()
        exercice.statut = ExerciceStatut.OUVERT
        db.commit()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la clôture : {str(exc)}",
        ) from exc


def annuler_cloture_en_cours(
    db: Session,
    exercice_id: int,
    current_user: User,
) -> ExerciceComptable:
    """Annule une clôture bloquée en EN_COURS_CLOTURE uniquement."""
    exercice = db.get(ExerciceComptable, exercice_id)
    if not exercice:
        raise HTTPException(status_code=404, detail="Exercice introuvable")

    if exercice.statut == ExerciceStatut.CLOS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="EXERCICE_CLOS_IRREVERSIBLE",
        )
    if exercice.statut == ExerciceStatut.OUVERT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="L'exercice n'est pas en cours de clôture.",
        )

    # Supprimer les écritures générées dans CLOTURE et AN pour cet exercice
    journal_cloture = db.query(Journal).filter(Journal.code == "CLOTURE").first()
    journal_an = db.query(Journal).filter(Journal.code == "AN").first()

    for journal in filter(None, [journal_cloture, journal_an]):
        ecritures = (
            db.query(EcritureGrandLivre)
            .filter(
                EcritureGrandLivre.journal_id == journal.id,
                EcritureGrandLivre.date_ecriture >= exercice.date_debut,
                EcritureGrandLivre.date_ecriture <= exercice.date_fin,
            )
            .all()
        )
        for e in ecritures:
            db.delete(e)

    exercice.statut = ExerciceStatut.OUVERT
    db.commit()
    db.refresh(exercice)
    return exercice
