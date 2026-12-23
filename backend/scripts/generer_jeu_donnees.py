"""Génère un jeu de données de démonstration volumineux (≥ 300 lignes par table métier) sur ~24 mois d'activité.

Deux modes :
  --base-jetable  base vide (SYSCOHADA, déjà seedée : `python -m seeders`) :
      DATABASE_URL=sqlite:///demo.db TENANTS_FILES_ROOT=/tmp/demo-fichiers python scripts/generer_jeu_donnees.py --base-jetable
  --ajouter       base déjà utilisée : n'écrit qu'après le dernier exercice clos, réutilise banques et axes existants,
                  préfixe ses codes par « DEMO- » ; refuse un second passage. Faire une sauvegarde avant.

Refuse de tourner si DATABASE_URL pointe un hôte distant.
Les écritures du grand livre sont toujours équilibrées ; les montants des documents correspondent au grand livre.
"""
import argparse
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import models  # noqa: E402
from database import _fallback_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

MIN_LIGNES = 300
DEBUT = datetime(2025, 1, 6, tzinfo=timezone.utc)
FIN = datetime(2026, 12, 15, tzinfo=timezone.utc)
AUJOURDHUI = FIN
P = ""            # préfixe des codes (« DEMO- » en mode --ajouter)
AJOUT = False
TVA = Decimal("0.18")
rnd = random.Random(20261218)


def q(v) -> Decimal:
    return Decimal(v).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def date_alea(debut=None, fin=None) -> datetime:
    debut, fin = debut or DEBUT, fin or FIN
    return debut + timedelta(seconds=rnd.randint(0, int((fin - debut).total_seconds())))


def configurer_ajout(db) -> None:
    """Mode --ajouter : période = lendemain du dernier exercice clos → aujourd'hui ; codes préfixés."""
    global DEBUT, FIN, AUJOURDHUI, P, AJOUT
    AJOUT, P = True, "DEMO-"
    if db.query(models.Tiers).filter(models.Tiers.code.like("DEMO-%")).first():
        sys.exit("Refus : le jeu de démonstration est déjà présent (codes DEMO-…).")
    dernier_clos = (db.query(models.ExerciceComptable).filter(models.ExerciceComptable.statut == models.ExerciceStatut.CLOS)
                    .order_by(models.ExerciceComptable.date_fin.desc()).first())
    DEBUT = (dernier_clos.date_fin + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0) if dernier_clos \
        else datetime(datetime.now(timezone.utc).year, 1, 1, tzinfo=timezone.utc)
    if DEBUT.tzinfo is None:
        DEBUT = DEBUT.replace(tzinfo=timezone.utc)
    FIN = datetime.now(timezone.utc) - timedelta(days=1)
    AUJOURDHUI = FIN
    clos = db.query(models.PeriodeComptable).filter(models.PeriodeComptable.is_closed == True).all()  # noqa: E712
    # on commence après la dernière période clôturée (au plus tard à la fin de son mois)
    for pc in clos:
        lendemain = datetime(pc.exercice + (pc.mois_fin // 12), pc.mois_fin % 12 + 1, 1, tzinfo=timezone.utc)
        if lendemain > DEBUT:
            DEBUT = lendemain
    for pc in clos:
        debut_p = datetime(pc.exercice, pc.mois_debut, 1, tzinfo=timezone.utc)
        fin_p = datetime(pc.exercice + (pc.mois_fin // 12), pc.mois_fin % 12 + 1, 1, tzinfo=timezone.utc)
        if debut_p < FIN and fin_p > DEBUT:
            sys.exit(f"Refus : la période clôturée « {pc.libelle} » chevauche la plage de génération.")
    print(f"Mode --ajouter : écritures du {DEBUT.date()} au {FIN.date()}, codes préfixés « {P} ».")


def verifier_base_jetable(db, url: str) -> None:
    hote_ok = url.startswith("sqlite") or any(h in url for h in ("@localhost", "@127.0.0.1", "@db:", "@::1"))
    if not hote_ok:
        sys.exit("Refus : DATABASE_URL ne pointe pas une base locale.")
    if "syscora_prod" in url or "brindoujunior" in url:
        sys.exit("Refus : cette base ressemble à la production.")
    if not os.getenv("TENANTS_FILES_ROOT"):
        sys.exit("Refus : définissez TENANTS_FILES_ROOT (dossier jetable) pour les pièces jointes.")
    if not AJOUT and db.query(models.Facture).count() > 0:
        sys.exit("Refus : la base contient déjà des factures (jeu de données déjà généré ou base réelle).")


class Gen:
    def __init__(self, db):
        self.db = db
        self.user = db.query(models.User).order_by(models.User.id).first()
        if not self.user:
            sys.exit("Aucun utilisateur : lancez d'abord le seeder (python -m seeders).")
        plan = models.PlanComptable.SYSCOHADA.value
        self.cg = {c.numero: c for c in db.query(models.CompteGeneral).filter(models.CompteGeneral.chart_of_accounts == plan)}
        self.charges = [n for n, c in self.cg.items() if n.startswith("60") and len(n) == 3 and c.allow_manual_entry][:8] or ["601"]
        self.produits = [n for n, c in self.cg.items() if n.startswith("70") and len(n) == 3 and c.allow_manual_entry][:6] or ["701"]
        for n in ("411", "401", "521", "601", "701", "4431", "4451"):
            if n not in self.cg:
                sys.exit(f"Compte SYSCOHADA {n} absent : base non seedée en SYSCOHADA.")
        self.j = {j.code: j for j in db.query(models.Journal)}
        self.tva18 = self._taux(18.0)
        self.seq: dict[str, int] = {}

    def _taux(self, taux):
        t = self.db.query(models.TauxTVA).filter(models.TauxTVA.taux == taux).first()
        if not t:
            t = models.TauxTVA(taux=taux, libelle=f"TVA {taux:g} %")
            self.db.add(t)
            self.db.flush()
        return t

    def num(self, prefixe: str, annee: int) -> str:
        cle = f"{prefixe}-{annee}"
        self.seq[cle] = self.seq.get(cle, 0) + 1
        return f"{prefixe}-{annee}-{self.seq[cle]:05d}"

    def gl(self, journal: str, date: datetime, libelle: str, lignes: list[tuple[str, Decimal, Decimal]]) -> models.EcritureGrandLivre:
        assert sum(d for _, d, _ in lignes) == sum(c for _, _, c in lignes), libelle
        e = models.EcritureGrandLivre(
            reference=self.num(f"GL-{journal}", date.year), date_ecriture=date, libelle=libelle,
            journal_id=self.j[journal].id, user_id=self.user.id)
        e.lignes = [models.LigneEcriture(compte_id=self.cg[n].id, debit=d, credit=c) for n, d, c in lignes]
        self.db.add(e)
        return e

    def compter(self, modele) -> int:
        return self.db.query(modele).count()


def lignes_doc(g: Gen, n: int):
    out = []
    for i in range(n):
        qte = rnd.randint(1, 20)
        pu = q(rnd.randint(50, 900) * 100)
        ht = q(qte * pu)
        tva = q(ht * TVA)
        out.append(dict(designation=rnd.choice(DESIGNATIONS), quantite=qte, prix_unitaire_ht=pu,
                        montant_ht=ht, montant_tva=tva, montant_ttc=ht + tva))
    return out


DESIGNATIONS = ["Prestation de conseil", "Maintenance applicative", "Formation", "Licence logiciel", "Audit comptable",
                "Fourniture de bureau", "Transport", "Hébergement", "Support technique", "Travaux d'installation",
                "Étude de marché", "Développement sur mesure", "Location de matériel", "Assistance fiscale"]
NOMS = ["Abidjan Négoce", "Sahel Distribution", "Ivoire Services", "Lagune Informatique", "Baoulé Transport", "Comoé Agro",
        "Atlantique Logistique", "Soleil Couture", "Bandama Énergie", "Kossou Matériaux", "Taï Bois", "Mono Pharma"]


def generer(db) -> dict:
    g = Gen(db)
    u = g.user.id

    # ── Référentiels ──────────────────────────────────────────────────────────
    banques = []
    if AJOUT:
        banques = db.query(models.CompteBancaire).filter(models.CompteBancaire.is_active == True).all()  # noqa: E712
    if not banques:
        for i, nom in enumerate(["Banque principale", "Banque secondaire", "Compte épargne"], 1):
            b = models.CompteBancaire(code=f"BQ{i}", libelle=nom, compte_gl_id=g.cg["521"].id)
            db.add(b)
            banques.append(b)
    clients, fournisseurs = [], []
    for i in range(1, 321):
        est_client = i % 2 == 0
        t = models.Tiers(code=f"{P}{'CLI' if est_client else 'FOU'}{i:04d}", raison_sociale=f"{rnd.choice(NOMS)} {i}",
                         type=models.TypeTiers.CLIENT if est_client else models.TypeTiers.FOURNISSEUR,
                         email=f"contact{i}@exemple.ci", code_pays="CI",
                         compte_client_id=g.cg["411"].id if est_client else None,
                         compte_fournisseur_id=None if est_client else g.cg["401"].id)
        db.add(t)
        (clients if est_client else fournisseurs).append(t)
    articles = []
    for i in range(1, 321):
        a = models.Article(code=f"{P}ART{i:04d}", designation=f"{rnd.choice(DESIGNATIONS)} #{i}",
                           type=rnd.choice(list(models.TypeArticle)), prix_unitaire_ht=q(rnd.randint(20, 800) * 100),
                           taux_tva_id=g.tva18.id, compte_produit_id=g.cg["701"].id)
        db.add(a)
        articles.append(a)
    axes = []
    if AJOUT:
        axes = db.query(models.AxeAnalytique).filter(models.AxeAnalytique.is_active == True).all()  # noqa: E712
    for code, lib, typ in ([] if len(axes) >= 2 else [("CC-IT", "Informatique", models.TypeAxe.CENTRE_COUT), ("CC-MKT", "Marketing", models.TypeAxe.CENTRE_COUT),
                           ("DEP-FIN", "Finance", models.TypeAxe.DEPARTEMENT), ("DEP-RH", "Ressources humaines", models.TypeAxe.DEPARTEMENT),
                           ("PRJ-ALPHA", "Projet Alpha", models.TypeAxe.PROJET), ("PRJ-BETA", "Projet Beta", models.TypeAxe.PROJET)]):
        ax = models.AxeAnalytique(code=f"{P}{code}", libelle=lib, type=typ)
        db.add(ax)
        axes.append(ax)
    cpt_an = []
    for i in range(1, 321):
        c = models.CompteAnalytique(code=f"{P}AN{i:04d}", libelle=f"Compte analytique {i}",
                                    type=rnd.choice(list(models.TypeCompte)))
        db.add(c)
        cpt_an.append(c)
    db.flush()
    for i in range(1, 321):
        db.add(models.SectionAnalytique(code=f"{P}SEC{i:04d}", libelle=f"Section {i}", axe_id=rnd.choice(axes).id))

    # ── Exercices et périodes ────────────────────────────────────────────────
    for annee, statut in [(a, models.ExerciceStatut.OUVERT) for a in range(DEBUT.year, FIN.year + 1)]:
        if not db.query(models.ExerciceComptable).filter(models.ExerciceComptable.annee == annee).first():
            db.add(models.ExerciceComptable(annee=annee, date_debut=datetime(annee, 1, 1, tzinfo=timezone.utc),
                                            date_fin=datetime(annee, 12, 31, tzinfo=timezone.utc), statut=statut))
    db.flush()

    # ── Ventes : factures, GL, paiements, banque, relances, avoirs ───────────
    factures_vente = []
    transactions = []
    paiements_gl = []   # (transaction, ligne banque) pour le rapprochement
    for i in range(1, 561):
        d = date_alea()
        cli = rnd.choice(clients)
        lg = lignes_doc(g, rnd.randint(1, 3))
        ht, tva = sum(l["montant_ht"] for l in lg), sum(l["montant_tva"] for l in lg)
        ttc = ht + tva
        age = (AUJOURDHUI - d).days
        tirage = rnd.random()
        if tirage < 0.04:
            statut = "BROUILLON"
        elif tirage < 0.07:
            statut = "ANNULEE"
        elif age > 45 and tirage < 0.82:
            statut = "PAYEE"
        elif age <= 45 and tirage < 0.45:
            statut = "PAYEE"
        else:
            statut = "EMISE"
        f = models.Facture(numero=g.num("FA", d.year), type="VENTE", statut=statut, tiers_id=cli.id, date_facture=d,
                           date_echeance=d + timedelta(days=30), total_ht=ht, total_tva=tva, total_ttc=ttc, user_id=u)
        f.lignes = [models.LigneFacture(taux_tva_id=g.tva18.id, **l) for l in lg]
        db.add(f)
        if statut in ("EMISE", "PAYEE"):
            e = g.gl("VTE", d, f"Facture {f.numero}", [("411", ttc, Decimal(0)), (rnd.choice(g.produits), Decimal(0), ht), ("4431", Decimal(0), tva)])
            db.flush()
            f.ecriture_gl_id = e.id
            factures_vente.append((f, statut))
            reglements = []
            if statut == "PAYEE":
                reglements = [(ttc, d + timedelta(days=rnd.randint(3, 40)))]
            elif rnd.random() < 0.2:
                part = q(ttc * Decimal(rnd.choice([0.3, 0.5, 0.7])))
                reglements = [(part, d + timedelta(days=rnd.randint(3, 25)))]
            for montant, dp in reglements:
                dp = min(dp, AUJOURDHUI)
                banque = rnd.choice(banques)
                eg = g.gl("BNQ", dp, f"Règlement {f.numero}", [("521", montant, Decimal(0)), ("411", Decimal(0), montant)])
                db.flush()
                db.add(models.Paiement(facture_id=f.id, montant=montant, date_paiement=dp, mode=rnd.choice(list(models.ModePaiement)),
                                       compte_bancaire_id=banque.id, ecriture_gl_id=eg.id, reference=f"REG-{f.numero}"))
                tr = models.TransactionBancaire(compte_bancaire_id=banque.id, date_operation=dp.date().isoformat(),
                                                libelle=f"VIR RECU {cli.raison_sociale}", montant=montant, sens="CREDIT",
                                                reference_banque=f"BK{len(transactions):06d}", ecriture_gl_id=eg.id,
                                                is_reconciled=rnd.random() < 0.7)
                db.add(tr)
                transactions.append((tr, eg))
        else:
            factures_vente.append((f, statut))
    db.flush()

    # ── Achats ───────────────────────────────────────────────────────────────
    for i in range(1, 421):
        d = date_alea()
        fou = rnd.choice(fournisseurs)
        lg = lignes_doc(g, rnd.randint(1, 3))
        ht, tva = sum(l["montant_ht"] for l in lg), sum(l["montant_tva"] for l in lg)
        ttc = ht + tva
        payee = (AUJOURDHUI - d).days > 40 and rnd.random() < 0.8
        f = models.Facture(numero=g.num("FF", d.year), type="ACHAT", statut="PAYEE" if payee else "EMISE", tiers_id=fou.id,
                           date_facture=d, date_echeance=d + timedelta(days=30), reference_externe=f"F{rnd.randint(1000, 99999)}",
                           total_ht=ht, total_tva=tva, total_ttc=ttc, user_id=u)
        f.lignes = [models.LigneFacture(taux_tva_id=g.tva18.id, **l) for l in lg]
        db.add(f)
        e = g.gl("ACH", d, f"Facture fournisseur {f.numero}", [(rnd.choice(g.charges), ht, Decimal(0)), ("4451", tva, Decimal(0)), ("401", Decimal(0), ttc)])
        db.flush()
        f.ecriture_gl_id = e.id
        if payee:
            dp = min(d + timedelta(days=rnd.randint(5, 35)), AUJOURDHUI)
            banque = rnd.choice(banques)
            eg = g.gl("BNQ", dp, f"Paiement {f.numero}", [("401", ttc, Decimal(0)), ("521", Decimal(0), ttc)])
            db.flush()
            db.add(models.Paiement(facture_id=f.id, montant=ttc, date_paiement=dp, mode=models.ModePaiement.VIREMENT,
                                   compte_bancaire_id=banque.id, ecriture_gl_id=eg.id, reference=f"PAY-{f.numero}"))
            tr = models.TransactionBancaire(compte_bancaire_id=banque.id, date_operation=dp.date().isoformat(),
                                            libelle=f"VIR EMIS {fou.raison_sociale}", montant=ttc, sens="DEBIT",
                                            reference_banque=f"BK{len(transactions):06d}", ecriture_gl_id=eg.id,
                                            is_reconciled=rnd.random() < 0.7)
            db.add(tr)
            transactions.append((tr, eg))
    # frais bancaires non rapprochés
    for i in range(80):
        d = date_alea()
        db.add(models.TransactionBancaire(compte_bancaire_id=rnd.choice(banques).id, date_operation=d.date().isoformat(),
                                          libelle="FRAIS DE TENUE DE COMPTE", montant=q(rnd.randint(5, 40) * 100), sens="DEBIT",
                                          reference_banque=f"BK{len(transactions) + i + 100000:06d}"))
    db.flush()

    # rapprochements pour les transactions marquées rapprochées
    for tr, eg in transactions:
        if tr.is_reconciled:
            lg_banque = next(l for l in eg.lignes if l.compte_id == g.cg["521"].id)
            db.add(models.RapprochementBancaire(transaction_id=tr.id, ligne_ecriture_id=lg_banque.id,
                                                mode=rnd.choice(list(models.ModeRapprochement))))

    # relances : factures de vente émises en retard
    en_retard = [f for f, s in factures_vente if s == "EMISE" and f.date_echeance < AUJOURDHUI - timedelta(days=5)]
    for i in range(MIN_LIGNES + 60):
        f = rnd.choice(en_retard)
        db.add(models.RelanceClient(tiers_id=f.tiers_id, facture_id=f.id,
                                    date_relance=min(AUJOURDHUI, f.date_echeance + timedelta(days=rnd.randint(7, 90))),
                                    niveau=rnd.randint(1, 3), canal=rnd.choice(list(models.RelanceCanal)),
                                    statut=rnd.choice(list(models.RelanceStatut)), created_by_id=u,
                                    email_destinataire="contact@exemple.ci", objet_email=f"Relance {f.numero}"))

    # avoirs sur factures de vente émises ou payées
    candidates = [f for f, s in factures_vente if s in ("EMISE", "PAYEE")]
    for f in rnd.sample(candidates, MIN_LIGNES + 20):
        d = min(AUJOURDHUI, f.date_facture + timedelta(days=rnd.randint(5, 60)))
        part = Decimal(rnd.choice([0.1, 0.25, 0.5]))
        ht, tva = q(f.total_ht * part), q(f.total_tva * part)
        statut = rnd.choice([models.AvoirStatut.EMIS] * 4 + [models.AvoirStatut.BROUILLON])
        av = models.Avoir(numero_avoir=g.num("AV", d.year), facture_origine_id=f.id, tiers_id=f.tiers_id, date_avoir=d,
                          motif=rnd.choice(["Retour marchandise", "Erreur de facturation", "Geste commercial"]),
                          montant_ht=ht, montant_tva=tva, montant_ttc=ht + tva, statut=statut, created_by_id=u)
        av.lignes = [models.LigneAvoir(designation="Avoir partiel", quantite=1, prix_unitaire_ht=ht, montant_ht=ht,
                                       montant_tva=tva, montant_ttc=ht + tva)]
        db.add(av)
        if statut == models.AvoirStatut.EMIS:
            e = g.gl("VTE", d, f"Avoir {av.numero_avoir}", [(rnd.choice(g.produits), ht, Decimal(0)), ("4431", tva, Decimal(0)), ("411", Decimal(0), ht + tva)])
            db.flush()
            av.ecriture_gl_id = e.id

    # devis
    for i in range(MIN_LIGNES + 40):
        d = date_alea()
        lg = lignes_doc(g, rnd.randint(1, 4))
        ht, tva = sum(l["montant_ht"] for l in lg), sum(l["montant_tva"] for l in lg)
        # « Expiré » n'est jamais stocké au hasard : un devis envoyé dont la validité est passée s'affiche expiré tout seul
        statut = rnd.choice([st for st in models.DevisStatut if st != models.DevisStatut.EXPIRE])
        dv = models.Devis(numero=g.num("DV", d.year), statut=statut, tiers_id=rnd.choice(clients).id, date_devis=d,
                          date_validite=d + timedelta(days=30), total_ht=ht, total_tva=tva, total_ttc=ht + tva, user_id=u)
        dv.lignes = [models.LigneDevis(taux_tva_id=g.tva18.id, **l) for l in lg]
        db.add(dv)

    # factures récurrentes
    for i in range(1, MIN_LIGNES + 21):
        d = date_alea()
        fr = models.FactureRecurrente(libelle=f"Abonnement {i}", tiers_id=rnd.choice(clients).id,
                                      periodicite=rnd.choice(list(models.PeriodiciteRecurrence)), jour_emission=rnd.randint(1, 28),
                                      date_debut=d, prochaine_emission=d + timedelta(days=30), echeance_jours=30,
                                      is_active=False,  # en pause : sinon chaque modèle crée des brouillons tous les jours dans la liste des factures
                                      nb_factures_generees=rnd.randint(0, 12), user_id=u)
        fr.lignes = [models.LigneFactureRecurrente(designation=rnd.choice(DESIGNATIONS), quantite=1,
                                                   prix_unitaire_ht=q(rnd.randint(50, 500) * 100), taux_tva_id=g.tva18.id)]
        db.add(fr)

    # écritures manuelles OD (loyers, salaires, amortissements…) pour étoffer le grand livre
    for i in range(MIN_LIGNES):
        d = date_alea()
        m = q(rnd.randint(20, 400) * 1000)
        g.gl("OD", d, rnd.choice(["Régularisation", "Charge à payer", "Écriture de régularisation"]),
             [(rnd.choice(g.charges), m, Decimal(0)), ("521", Decimal(0), m)])

    # analytique
    for i in range(1, MIN_LIGNES + 101):
        d = date_alea()
        m = float(q(rnd.randint(10, 900) * 1000))
        cpt = rnd.choice(cpt_an)
        sens = {models.TypeCompte.CHARGE: models.SensEcriture.DEBIT, models.TypeCompte.PRODUIT: models.SensEcriture.CREDIT}.get(
            cpt.type, rnd.choice(list(models.SensEcriture)))
        ea = models.EcritureAnalytique(reference=g.num("ECR", d.year), date_ecriture=d, libelle=rnd.choice(DESIGNATIONS),
                                       montant=m, sens=sens, devise="XOF",
                                       compte_id=cpt.id, axe_id=rnd.choice(axes).id, user_id=u)
        db.add(ea)
        db.flush()
        if i <= MIN_LIGNES + 20:
            rep = models.RepartitionAnalytique(ecriture_id=ea.id)
            a1, a2 = rnd.sample(axes, 2)
            rep.lignes = [models.RepartitionLigne(axe_id=a1.id, pourcentage=Decimal("70"), montant_reparti=q(m * 0.7)),
                          models.RepartitionLigne(axe_id=a2.id, pourcentage=Decimal("30"), montant_reparti=q(m * 0.3))]
            db.add(rep)

    # règles de répartition et historique d'exécutions
    regles = []
    for i in range(1, MIN_LIGNES + 1):
        r = models.RegleRepartition(libelle=f"Règle {i}", type_cle=rnd.choice(list(models.TypeCleRepartition)),
                                    axe_cible_id=rnd.choice(axes).id, compte_prefix="6")
        a1, a2 = rnd.sample(axes, 2)
        r.lignes = [models.RegleRepartitionLigne(axe_id=a1.id, pourcentage=Decimal("60")),
                    models.RegleRepartitionLigne(axe_id=a2.id, pourcentage=Decimal("40"))]
        db.add(r)
        regles.append(r)
    db.flush()
    for i in range(MIN_LIGNES + 20):
        n = rnd.randint(1, 30)
        db.add(models.ExecutionRepartition(regle_id=rnd.choice(regles).id, mode=rnd.choice(list(models.ModeExecutionRepartition)),
                                           nb_cibles=n, nb_traitees=n, nb_ignorees=0, montant_total=q(rnd.randint(10, 900) * 1000),
                                           executed_by=u, executed_at=date_alea()))

    # périodes mensuelles
    for annee in range(DEBUT.year, FIN.year + 1):
        for m in range(1, 13):
            if not db.query(models.PeriodeComptable).filter(models.PeriodeComptable.exercice == annee,
                                                            models.PeriodeComptable.mois_debut == m).first():
                db.add(models.PeriodeComptable(libelle=f"{annee}-{m:02d}", exercice=annee, mois_debut=m, mois_fin=m))

    # budgets (un par centre et par exercice) et leurs lignes
    comptes_charges = [c for n, c in g.cg.items() if n.startswith("6")][:60] or [g.cg["601"]]
    for i in range(MIN_LIGNES + 10):
        b = models.Budget(libelle=f"{P}Budget {rnd.choice(NOMS)} {i + 1}", exercice=DEBUT.year + i % (FIN.year - DEBUT.year + 1), type="ANNUEL", user_id=u)
        for _ in range(2):
            b.lignes.append(models.LigneBudget(compte_id=rnd.choice(comptes_charges).id, axe_id=rnd.choice(axes).id,
                                               montant_prevu=q(rnd.randint(100, 9000) * 1000)))
        db.add(b)
    db.flush()

    # pièces jointes : vrais petits PDF écrits dans TENANTS_FILES_ROOT
    import piece_jointe_service
    pdf = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n" \
          b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 100]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
    cibles = [(models.EntitePieceJointe.FACTURE, f.id) for f, _ in factures_vente]
    for i in range(MIN_LIGNES + 20):
        typ, eid = rnd.choice(cibles)
        piece_jointe_service.sauvegarder(db, tenant_slug="default", entite_type=typ, entite_id=eid,
                                         nom_fichier=f"justificatif-{i + 1}.pdf", data=pdf, user_id=u)
    db.commit()

    tables = [models.Tiers, models.Article, models.Facture, models.LigneFacture, models.Paiement, models.Avoir, models.LigneAvoir,
              models.Devis, models.LigneDevis, models.RelanceClient, models.FactureRecurrente, models.LigneFactureRecurrente,
              models.EcritureGrandLivre, models.LigneEcriture, models.TransactionBancaire, models.RapprochementBancaire,
              models.CompteAnalytique, models.SectionAnalytique, models.EcritureAnalytique, models.RepartitionAnalytique,
              models.RepartitionLigne, models.RegleRepartition, models.RegleRepartitionLigne, models.ExecutionRepartition,
              models.Budget, models.LigneBudget, models.PeriodeComptable, models.PieceJointe]
    return {m.__tablename__: g.compter(m) for m in tables}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base-jetable", action="store_true", help="confirme que la base visée est jetable (et vide)")
    p.add_argument("--ajouter", action="store_true", help="ajoute le jeu à une base déjà utilisée (après le dernier exercice clos)")
    args = p.parse_args()
    if not (args.base_jetable or args.ajouter):
        sys.exit("Ajoutez --base-jetable (base vide) ou --ajouter (base déjà utilisée, sauvegardée).")
    db = sessionmaker(bind=_fallback_engine)()
    try:
        if args.ajouter:
            configurer_ajout(db)
        verifier_base_jetable(db, str(_fallback_engine.url))
        comptes = generer(db)
    finally:
        db.close()
    for t, n in sorted(comptes.items()):
        print(f"{n:6d}  {t}{'' if n >= MIN_LIGNES else '   < ' + str(MIN_LIGNES)}")


if __name__ == "__main__":
    main()
