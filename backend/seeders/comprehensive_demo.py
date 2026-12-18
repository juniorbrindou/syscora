from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import random

from sqlalchemy.orm import Session
import models

logger = logging.getLogger("syscora.seeders.comprehensive")

def seed_comprehensive_history(db: Session, admin_id: int) -> None:
    """Génère un historique complet et réaliste pour une instance de démonstration."""
    logger.info("Début du seeding de l'historique complet...")
    
    # Configuration globale
    _setup_parametres_societe(db)
    
    # Structure Analytique & Utilisateurs
    _seed_users(db)
    axes_map, comptes_analytiques_map = _seed_analytique(db)
    _seed_regles_repartition(db, axes_map)
    
    # Exercices & Périodes (2024, 2025, 2026)
    _seed_exercices_periodes(db, admin_id)
    
    # Budgets (2025 clôturé, 2026 en cours)
    _seed_budgets(db, admin_id)
    
    # Tiers & Banque
    tiers_map = _seed_tiers(db)
    banque_map = _seed_comptes_bancaires(db)
    
    # Factures, Avoirs, Paiements, Rapprochement, Ecritures
    _seed_facturation_et_tresorerie(
        db, 
        admin_id, 
        tiers_map, 
        banque_map, 
        comptes_analytiques_map, 
        axes_map
    )
    
    logger.info("Fin du seeding de l'historique complet.")


def _setup_parametres_societe(db: Session) -> None:
    param = db.query(models.ParametresSociete).first()
    if not param:
        param = models.ParametresSociete(
            nom="Agence Digitale Syscora",
            adresse="123 Avenue de l'Innovation\n75000 Paris",
            siret="12345678900012",
            tva_intracom="FR12123456789",
        )
        db.add(param)
        db.flush()


def _seed_users(db: Session) -> None:
    from auth import hash_password
    
    # Manager
    if not db.query(models.User).filter_by(email="manager@demo.com").first():
        db.add(models.User(
            email="manager@demo.com",
            full_name="Alice (Manager)",
            hashed_password=hash_password("Password123!"),
            role=models.RoleEnum.MANAGER,
            is_email_verified=True,
            is_active=True,
        ))
        
    # Comptable
    if not db.query(models.User).filter_by(email="comptable@demo.com").first():
        db.add(models.User(
            email="comptable@demo.com",
            full_name="Bob (Comptable)",
            hashed_password=hash_password("Password123!"),
            role=models.RoleEnum.COMPTABLE,
            is_email_verified=True,
            is_active=True,
        ))
    db.flush()


def _seed_analytique(db: Session) -> tuple[dict, dict]:
    comptes_data = [
        ("601000", "Achats de matériels/licences", models.TypeCompte.CHARGE),
        ("604000", "Sous-traitance", models.TypeCompte.CHARGE),
        ("613200", "Locations immobilières (Bureaux)", models.TypeCompte.CHARGE),
        ("623000", "Publicité et Marketing", models.TypeCompte.CHARGE),
        ("626000", "Frais postaux et télécom", models.TypeCompte.CHARGE),
        ("627000", "Services bancaires", models.TypeCompte.CHARGE),
        ("641000", "Rémunérations du personnel", models.TypeCompte.CHARGE),
        ("706000", "Prestations de services", models.TypeCompte.PRODUIT),
    ]
    comptes_map = {}
    for code, libelle, typ in comptes_data:
        # Un seul libellé par numéro : celui du plan comptable quand il existe
        general = db.query(models.CompteGeneral).filter_by(numero=code, chart_of_accounts="PCG").first()
        if general:
            libelle = general.libelle
        c = db.query(models.CompteAnalytique).filter_by(code=code).first()
        if not c:
            c = models.CompteAnalytique(code=code, libelle=libelle, type=typ)
            db.add(c)
        comptes_map[code] = c

    axes_data = [
        ("CC-IT", "Pôle Technique (Dev/IT)", models.TypeAxe.CENTRE_COUT),
        ("CC-MKT", "Pôle Marketing & Com", models.TypeAxe.CENTRE_COUT),
        ("CC-ADM", "Administration / Direction", models.TypeAxe.CENTRE_COUT),
        ("PRJ-ERP", "Implémentation ERP Client", models.TypeAxe.PROJET),
        ("PRJ-WEB", "Refonte Site Web E-Commerce", models.TypeAxe.PROJET),
    ]
    axes_map = {}
    for code, libelle, typ in axes_data:
        a = db.query(models.AxeAnalytique).filter_by(code=code).first()
        if not a:
            a = models.AxeAnalytique(code=code, libelle=libelle, type=typ)
            db.add(a)
        axes_map[code] = a

    db.flush()
    return axes_map, comptes_map


def _seed_regles_repartition(db: Session, axes_map: dict) -> None:
    if db.query(models.RegleRepartition).first():
        return
        
    axe_it = axes_map.get("CC-IT")
    axe_mkt = axes_map.get("CC-MKT")
    axe_adm = axes_map.get("CC-ADM")
    
    if axe_it and axe_mkt and axe_adm:
        regle = models.RegleRepartition(
            libelle="Frais Généraux Locaux (50/30/20)",
            type_cle=models.TypeCleRepartition.FIXE,
            axe_cible_id=None,
            compte_prefix="613", # Locations immobilières
            is_active=True,
        )
        db.add(regle)
        db.flush()
        db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe_it.id, pourcentage=50))
        db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe_mkt.id, pourcentage=30))
        db.add(models.RegleRepartitionLigne(regle_id=regle.id, axe_id=axe_adm.id, pourcentage=20))
        db.flush()


def _seed_exercices_periodes(db: Session, admin_id: int) -> None:
    utc = timezone.utc
    now = datetime.now(utc)
    
    exercices_data = [
        (2024, models.ExerciceStatut.CLOS),
        (2025, models.ExerciceStatut.CLOS),
        (2026, models.ExerciceStatut.OUVERT),
    ]
    
    mois_noms = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
    
    for annee, statut in exercices_data:
        ex = db.query(models.ExerciceComptable).filter_by(annee=annee).first()
        if not ex:
            ex = models.ExerciceComptable(
                annee=annee,
                date_debut=datetime(annee, 1, 1, tzinfo=utc),
                date_fin=datetime(annee, 12, 31, 23, 59, 59, tzinfo=utc),
                statut=statut,
            )
            db.add(ex)
            db.flush()
        
        for m in range(1, 13):
            is_past = (annee < now.year) or (annee == now.year and m < now.month)
            per_is_closed = is_past
            per = db.query(models.PeriodeComptable).filter_by(exercice=annee, mois_debut=m).first()
            if not per:
                per = models.PeriodeComptable(
                    libelle=f"{mois_noms[m-1]} {annee}",
                    exercice=annee,
                    mois_debut=m,
                    mois_fin=m,
                    is_closed=per_is_closed,
                    closed_at=now if per_is_closed else None,
                    closed_by_id=admin_id if per_is_closed else None,
                )
                db.add(per)
    db.flush()


def _seed_budgets(db: Session, admin_id: int) -> None:
    compte_produits = db.query(models.CompteGeneral).filter(
        models.CompteGeneral.numero.like("7%"), 
        models.CompteGeneral.is_active == True
    ).first()
    compte_charges = db.query(models.CompteGeneral).filter(
        models.CompteGeneral.numero.like("6%"), 
        models.CompteGeneral.is_active == True
    ).first()
    
    if not compte_produits or not compte_charges:
        return

    budgets = [
        (2025, "Budget Annuel 2025", [
            (compte_produits, Decimal("1200000.00"), "CA Prévisionnel"),
            (compte_charges, Decimal("850000.00"), "Charges Prévisionnelles"),
        ]),
        (2026, "Budget Annuel 2026", [
            (compte_produits, Decimal("1500000.00"), "CA Prévisionnel (Croissance)"),
            (compte_charges, Decimal("1000000.00"), "Charges Prévisionnelles"),
        ]),
    ]
    
    for annee, libelle, lignes in budgets:
        b = db.query(models.Budget).filter_by(exercice=annee).first()
        if not b:
            b = models.Budget(libelle=libelle, exercice=annee, type="ANNUEL", user_id=admin_id)
            db.add(b)
            db.flush()
            for cpt, mt, note in lignes:
                db.add(models.LigneBudget(
                    budget_id=b.id, compte_id=cpt.id, montant_prevu=mt, notes=note
                ))
            db.flush()


def _seed_tiers(db: Session) -> dict:
    tiers_data = [
        ("CLI-001", "Acme Corp", models.TypeTiers.CLIENT),
        ("CLI-002", "Globex Inc", models.TypeTiers.CLIENT),
        ("CLI-003", "Stark Industries", models.TypeTiers.CLIENT),
        ("CLI-004", "Wayne Enterprises", models.TypeTiers.CLIENT),
        ("CLI-005", "Umbrella Corp", models.TypeTiers.CLIENT),
        ("FRN-001", "AWS Web Services", models.TypeTiers.FOURNISSEUR),
        ("FRN-002", "Google Cloud", models.TypeTiers.FOURNISSEUR),
        ("FRN-003", "Bailleur Immobilier Paris", models.TypeTiers.FOURNISSEUR),
        ("FRN-004", "Consulting IT Partners", models.TypeTiers.FOURNISSEUR),
        ("FRN-005", "SNCF / Voyages", models.TypeTiers.FOURNISSEUR),
    ]
    tiers_map = {}
    for code, nom, typ in tiers_data:
        t = db.query(models.Tiers).filter_by(code=code).first()
        if not t:
            t = models.Tiers(code=code, raison_sociale=nom, type=typ)
            db.add(t)
        tiers_map[code] = t
    db.flush()
    return tiers_map


def _seed_comptes_bancaires(db: Session) -> dict:
    banques = [
        ("BNP Paribas (Principal)", "FR7630004123451234567890123", "BNPAFRPP", models.CompteGeneral.numero.like("512%"), "BNP-01"),
        ("Qonto (Frais)", "FR7616606000001234567890123", "QONTFR21", models.CompteGeneral.numero.like("512%"), "QNT-01"),
    ]
    banque_map = {}
    
    compte_gen_512 = db.query(models.CompteGeneral).filter(
        models.CompteGeneral.numero.like("512%"), 
        models.CompteGeneral.is_active == True
    ).first()
    
    for libelle, iban, bic, _, code in banques:
        b = db.query(models.CompteBancaire).filter_by(iban=iban).first()
        if not b:
            b = models.CompteBancaire(
                code=code,
                libelle=libelle,
                iban=iban,
                bic=bic,
                compte_gl_id=compte_gen_512.id if compte_gen_512 else None
            )
            db.add(b)
        banque_map[libelle] = b
    db.flush()
    return banque_map


def _seed_facturation_et_tresorerie(db: Session, admin_id: int, tiers_map: dict, banque_map: dict, comptes_analytiques: dict, axes: dict) -> None:
    if db.query(models.Facture).first():
        return

    utc = timezone.utc
    now = datetime.now(utc)
    
    tva_20 = db.query(models.TauxTVA).filter_by(taux=20.0).first()
    if not tva_20:
        tva_20 = models.TauxTVA(taux=20.0, libelle="TVA 20%")
        db.add(tva_20)
        db.flush()

    compte_bancaire = list(banque_map.values())[0] if banque_map else None

    # Comptes Généraux
    compte_cli = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.like("411%"), models.CompteGeneral.is_active == True).first()
    compte_frn = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.like("401%"), models.CompteGeneral.is_active == True).first()
    compte_vente = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.like("706%"), models.CompteGeneral.is_active == True).first()
    compte_achat = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.like("604%"), models.CompteGeneral.is_active == True).first()
    compte_tva_col = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.like("4457%"), models.CompteGeneral.is_active == True).first()
    compte_tva_ded = db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.like("4456%"), models.CompteGeneral.is_active == True).first()
    compte_banque_gl = compte_bancaire.compte_gl if compte_bancaire else db.query(models.CompteGeneral).filter(models.CompteGeneral.numero.like("512%"), models.CompteGeneral.is_active == True).first()

    journal_vte = db.query(models.Journal).filter_by(type=models.TypeJournal.VENTES).first()
    journal_ach = db.query(models.Journal).filter_by(type=models.TypeJournal.ACHATS).first()
    journal_bnq = db.query(models.Journal).filter_by(type=models.TypeJournal.BANQUE).first()

    clients = [t for code, t in tiers_map.items() if t.type == models.TypeTiers.CLIENT]
    fournisseurs = [t for code, t in tiers_map.items() if t.type == models.TypeTiers.FOURNISSEUR]

    seq_vte = 1
    seq_ach = 1

    # Generate invoices for the past 24 months
    for month_offset in range(24, -1, -1):
        target_date = now - timedelta(days=30 * month_offset)
        
        # 1. Facture Vente (Client)
        if clients:
            client = random.choice(clients)
            montant_ht = Decimal(random.randint(10, 150) * 100)
            montant_tva = montant_ht * Decimal("0.20")
            montant_ttc = montant_ht + montant_tva
            
            is_paid = month_offset > 2  # Older than 2 months -> paid
            
            f = models.Facture(
                numero=f"VT-{target_date.strftime('%Y%m')}-{seq_vte:04d}",
                type="VENTE",
                statut="PAYEE" if is_paid else "EMISE",
                tiers_id=client.id,
                date_facture=target_date,
                date_echeance=target_date + timedelta(days=30),
                total_ht=montant_ht,
                total_tva=montant_tva,
                total_ttc=montant_ttc,
                user_id=admin_id,
            )
            db.add(f)
            db.flush()
            seq_vte += 1
            
            db.add(models.LigneFacture(
                facture_id=f.id,
                designation="Prestation mensuelle / Forfait",
                quantite=Decimal("1"),
                prix_unitaire_ht=montant_ht,
                montant_ht=montant_ht,
                montant_tva=montant_tva,
                montant_ttc=montant_ttc,
                taux_tva_id=tva_20.id,
            ))
            
            # GL Ventes
            if journal_vte and compte_cli and compte_vente and compte_tva_col:
                egl = models.EcritureGrandLivre(
                    journal_id=journal_vte.id,
                    reference=f.numero,
                    date_ecriture=f.date_facture,
                    libelle=f"Facture client {client.raison_sociale}",
                    user_id=admin_id,
                )
                db.add(egl)
                db.flush()
                db.add(models.LigneEcriture(ecriture_id=egl.id, compte_id=compte_cli.id, debit=montant_ttc))
                db.add(models.LigneEcriture(ecriture_id=egl.id, compte_id=compte_vente.id, credit=montant_ht))
                db.add(models.LigneEcriture(ecriture_id=egl.id, compte_id=compte_tva_col.id, credit=montant_tva))
                db.flush()
                
            # Analytique Ventes
            cpt_ana = comptes_analytiques.get("706000")
            axe_ana = axes.get("PRJ-WEB")
            if cpt_ana and axe_ana:
                db.add(models.EcritureAnalytique(
                    reference=f.numero,
                    date_ecriture=f.date_facture,
                    libelle=f"CA {client.raison_sociale}",
                    montant=montant_ht,
                    sens=models.SensEcriture.CREDIT,
                    devise="EUR",
                    compte_id=cpt_ana.id,
                    axe_id=axe_ana.id,
                    user_id=admin_id,
                ))

            # Paiement (si payée)
            if is_paid and compte_bancaire and journal_bnq and compte_banque_gl:
                date_paiement = target_date + timedelta(days=15)
                p = models.Paiement(
                    reference=f"PAY-{f.numero}",
                    facture_id=f.id,
                    compte_bancaire_id=compte_bancaire.id,
                    date_paiement=date_paiement,
                    montant=montant_ttc,
                    mode=models.ModePaiement.VIREMENT,
                )
                db.add(p)
                db.flush()
                
                # Transaction Bancaire
                tb = models.TransactionBancaire(
                    compte_bancaire_id=compte_bancaire.id,
                    date_operation=date_paiement.strftime("%Y-%m-%d"),
                    date_valeur=date_paiement.strftime("%Y-%m-%d"),
                    libelle=f"Virement {client.raison_sociale} {f.numero}",
                    montant=montant_ttc,
                    sens="CREDIT",
                    reference_banque=f"REF-{p.id}",
                    is_reconciled=True,
                )
                db.add(tb)
                db.flush()
                
                # Rapprochement
                db.add(models.RapprochementBancaire(
                    transaction_id=tb.id,
                    ligne_ecriture_id=db.query(models.LigneEcriture).filter_by(compte_id=compte_cli.id).first().id, # Fallback, needs valid ligne_ecriture_id
                    mode=models.ModeRapprochement.AUTO,
                    user_id=admin_id,
                ))
                
                # GL Banque (Règlement)
                egl_p = models.EcritureGrandLivre(
                    journal_id=journal_bnq.id,
                    reference=p.reference,
                    date_ecriture=p.date_paiement,
                    libelle=f"Règlement Facture {f.numero}",
                    user_id=admin_id,
                )
                db.add(egl_p)
                db.flush()
                le_deb = models.LigneEcriture(ecriture_id=egl_p.id, compte_id=compte_banque_gl.id, debit=montant_ttc)
                db.add(le_deb)
                le_cre = models.LigneEcriture(ecriture_id=egl_p.id, compte_id=compte_cli.id, credit=montant_ttc)
                db.add(le_cre)
                db.flush()
                
                # Fix rapprochement ligne_ecriture_id
                rapp = db.query(models.RapprochementBancaire).filter_by(transaction_id=tb.id).first()
                if rapp:
                    rapp.ligne_ecriture_id = le_deb.id


        # 2. Facture Achat (Fournisseur)
        if fournisseurs:
            frn = random.choice(fournisseurs)
            montant_ht = Decimal(random.randint(5, 50) * 100)
            montant_tva = montant_ht * Decimal("0.20")
            montant_ttc = montant_ht + montant_tva
            
            is_paid = month_offset > 1
            
            f = models.Facture(
                numero=f"AC-{target_date.strftime('%Y%m')}-{seq_ach:04d}",
                type="ACHAT",
                statut="PAYEE" if is_paid else "EMISE",
                tiers_id=frn.id,
                date_facture=target_date,
                date_echeance=target_date + timedelta(days=30),
                total_ht=montant_ht,
                total_tva=montant_tva,
                total_ttc=montant_ttc,
                user_id=admin_id,
            )
            db.add(f)
            db.flush()
            seq_ach += 1
            
            db.add(models.LigneFacture(
                facture_id=f.id,
                designation="Abonnement / Sous-traitance",
                quantite=Decimal("1"),
                prix_unitaire_ht=montant_ht,
                montant_ht=montant_ht,
                montant_tva=montant_tva,
                montant_ttc=montant_ttc,
                taux_tva_id=tva_20.id,
            ))
            
            # GL Achats
            if journal_ach and compte_frn and compte_achat and compte_tva_ded:
                egl = models.EcritureGrandLivre(
                    journal_id=journal_ach.id,
                    reference=f.numero,
                    date_ecriture=f.date_facture,
                    libelle=f"Facture frn {frn.raison_sociale}",
                    user_id=admin_id,
                )
                db.add(egl)
                db.flush()
                db.add(models.LigneEcriture(ecriture_id=egl.id, compte_id=compte_achat.id, debit=montant_ht))
                db.add(models.LigneEcriture(ecriture_id=egl.id, compte_id=compte_tva_ded.id, debit=montant_tva))
                db.add(models.LigneEcriture(ecriture_id=egl.id, compte_id=compte_frn.id, credit=montant_ttc))
                db.flush()
                
            # Paiement
            if is_paid and compte_bancaire and journal_bnq and compte_banque_gl:
                date_paiement = target_date + timedelta(days=20)
                p = models.Paiement(
                    reference=f"PAY-{f.numero}",
                    facture_id=f.id,
                    compte_bancaire_id=compte_bancaire.id,
                    date_paiement=date_paiement,
                    montant=montant_ttc,
                    mode=models.ModePaiement.VIREMENT,
                )
                db.add(p)
                db.flush()
                
                # Transaction Bancaire
                tb = models.TransactionBancaire(
                    compte_bancaire_id=compte_bancaire.id,
                    date_operation=date_paiement.strftime("%Y-%m-%d"),
                    date_valeur=date_paiement.strftime("%Y-%m-%d"),
                    libelle=f"Prélèvement {frn.raison_sociale}",
                    montant=montant_ttc,
                    sens="DEBIT",
                    reference_banque=f"REF-{p.id}",
                    is_reconciled=True,
                )
                db.add(tb)
                db.flush()
                
                # Rapprochement (temporarily missing ligne_ecriture_id)
                rapp = models.RapprochementBancaire(
                    transaction_id=tb.id,
                    ligne_ecriture_id=db.query(models.LigneEcriture).filter_by(compte_id=compte_frn.id).first().id, # Fallback
                    mode=models.ModeRapprochement.AUTO,
                    user_id=admin_id,
                )
                db.add(rapp)
                
                # GL Banque
                egl_p = models.EcritureGrandLivre(
                    journal_id=journal_bnq.id,
                    reference=p.reference,
                    date_ecriture=p.date_paiement,
                    libelle=f"Règlement Frn {f.numero}",
                    user_id=admin_id,
                )
                db.add(egl_p)
                db.flush()
                db.add(models.LigneEcriture(ecriture_id=egl_p.id, compte_id=compte_frn.id, debit=montant_ttc))
                le_cre = models.LigneEcriture(ecriture_id=egl_p.id, compte_id=compte_banque_gl.id, credit=montant_ttc)
                db.add(le_cre)
                db.flush()
                
                rapp.ligne_ecriture_id = le_cre.id

    db.flush()
