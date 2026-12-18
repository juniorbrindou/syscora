import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, Column, DateTime, Enum as SQLEnum,
    Float, ForeignKey, Integer, String, Text, Numeric, UniqueConstraint
)
from sqlalchemy.orm import relationship

from database import Base


def _now():
    return datetime.now(timezone.utc)


# ── Enums ─────────────────────────────────────────────────────────────────────

class RoleEnum(str, enum.Enum):
    ADMIN = "admin"
    COMPTABLE = "comptable"
    MANAGER = "manager"


class TypeCompte(str, enum.Enum):
    CHARGE = "CHARGE"
    PRODUIT = "PRODUIT"
    NEUTRE = "NEUTRE"


class TypeAxe(str, enum.Enum):
    CENTRE_COUT = "CENTRE_COUT"
    PROJET = "PROJET"
    DEPARTEMENT = "DEPARTEMENT"


class SensEcriture(str, enum.Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


class ActionAudit(str, enum.Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    EXPORT = "EXPORT"


class TypeCompteGeneral(str, enum.Enum):
    ACTIF = "ACTIF"
    PASSIF = "PASSIF"
    CHARGE = "CHARGE"
    PRODUIT = "PRODUIT"
    BILAN = "BILAN"


class PlanComptable(str, enum.Enum):
    PCG = "PCG"
    SYSCOHADA = "SYSCOHADA"


class SystemAccountRole(str, enum.Enum):
    CLIENT = "CLIENT"
    FOURNISSEUR = "FOURNISSEUR"
    BANQUE = "BANQUE"
    CAISSE = "CAISSE"
    TVA_COLLECTEE = "TVA_COLLECTEE"
    TVA_DEDUCTIBLE = "TVA_DEDUCTIBLE"
    CAPITAL = "CAPITAL"
    RESULTAT = "RESULTAT"


class PlanCompteRole(str, enum.Enum):
    CLIENT_COLLECTIF = "CLIENT_COLLECTIF"
    FOURNISSEUR_COLLECTIF = "FOURNISSEUR_COLLECTIF"
    BANQUE = "BANQUE"
    CAISSE = "CAISSE"
    TVA_COLLECTEE = "TVA_COLLECTEE"
    TVA_DEDUCTIBLE = "TVA_DEDUCTIBLE"
    CAPITAL = "CAPITAL"
    RESULTAT = "RESULTAT"


class TypeJournal(str, enum.Enum):
    ACHATS = "ACHATS"
    VENTES = "VENTES"
    BANQUE = "BANQUE"
    CAISSE = "CAISSE"
    OPERATIONS_DIVERSES = "OPERATIONS_DIVERSES"


class TypeTiers(str, enum.Enum):
    CLIENT = "CLIENT"
    FOURNISSEUR = "FOURNISSEUR"
    LES_DEUX = "LES_DEUX"


# ── Core : Utilisateurs ───────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(200), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SQLEnum(RoleEnum, values_callable=lambda obj: [e.value for e in obj]), default=RoleEnum.COMPTABLE, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_email_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    ecritures = relationship("EcritureAnalytique", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")
    ecritures_gl = relationship("EcritureGrandLivre", back_populates="user")
    permission_overrides = relationship("UserPermission", back_populates="user", cascade="all, delete-orphan")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(SQLEnum(ActionAudit), nullable=False)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(50), nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    user = relationship("User", back_populates="audit_logs")


# ── Core : Tokens blacklistés ─────────────────────────────────────────────────

class BlacklistedToken(Base):
    __tablename__ = "blacklisted_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(500), unique=True, index=True, nullable=False)
    blacklisted_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String(255), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    user = relationship("User")


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String(255), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    user = relationship("User")


class UserPermission(Base):
    """Surcharge individuelle de permission (grant ou revoke) par rapport aux defaults du rôle."""
    __tablename__ = "user_permissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    permission = Column(String(100), nullable=False)
    granted = Column(Boolean, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    user = relationship("User", back_populates="permission_overrides")

    __table_args__ = (UniqueConstraint("user_id", "permission", name="uq_user_permission"),)


# ── Comptabilité Analytique ───────────────────────────────────────────────────

class CompteAnalytique(Base):
    __tablename__ = "comptes_analytiques"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, index=True, nullable=False)
    libelle = Column(String(200), nullable=False)
    type = Column(SQLEnum(TypeCompte), default=TypeCompte.CHARGE, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    ecritures = relationship("EcritureAnalytique", back_populates="compte")


class AxeAnalytique(Base):
    __tablename__ = "axes_analytiques"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, index=True, nullable=False)
    libelle = Column(String(200), nullable=False)
    type = Column(SQLEnum(TypeAxe), default=TypeAxe.CENTRE_COUT, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    ecritures = relationship("EcritureAnalytique", back_populates="axe")
    sections = relationship("SectionAnalytique", back_populates="axe")


class SectionAnalytique(Base):
    __tablename__ = "sections_analytiques"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), unique=True, index=True, nullable=False)
    libelle = Column(String(200), nullable=False)
    axe_id = Column(Integer, ForeignKey("axes_analytiques.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    axe = relationship("AxeAnalytique", back_populates="sections")


class EcritureAnalytique(Base):
    __tablename__ = "ecritures_analytiques"

    id = Column(Integer, primary_key=True, index=True)
    reference = Column(String(50), unique=True, index=True, nullable=False)
    date_ecriture = Column(DateTime(timezone=True), nullable=False)
    libelle = Column(Text, nullable=False)
    montant = Column(Float, nullable=False)
    sens = Column(SQLEnum(SensEcriture), nullable=False)
    devise = Column(String(3), default="EUR", nullable=False)
    compte_id = Column(Integer, ForeignKey("comptes_analytiques.id"), nullable=False)
    axe_id = Column(Integer, ForeignKey("axes_analytiques.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    compte = relationship("CompteAnalytique", back_populates="ecritures")
    axe = relationship("AxeAnalytique", back_populates="ecritures")
    user = relationship("User", back_populates="ecritures")


# ── Paramètres globaux ────────────────────────────────────────────────────────

class GlobalSetting(Base):
    __tablename__ = "global_settings"

    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(String(200), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


class ParametresSociete(Base):
    __tablename__ = "parametres_societe"

    id = Column(Integer, primary_key=True, default=1)
    nom = Column(String(200), nullable=False)
    adresse = Column(Text, nullable=False)
    siret = Column(String(14), nullable=True)
    tva_intracom = Column(String(20), nullable=True)
    rccm = Column(String(50), nullable=True)
    numero_contribuable = Column(String(30), nullable=True)
    pays = Column(String(2), nullable=True)
    devise = Column(String(3), nullable=True)
    logo_url = Column(String(500), nullable=True)
    logo_icon_url = Column(String(500), nullable=True)
    favicon_url = Column(String(500), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)


# ── Plan Comptable (PCG / SYSCOHADA) ─────────────────────────────────────────

class ChartRegistry(Base):
    __tablename__ = "chart_registry"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False)
    libelle = Column(String(200), nullable=False)
    version = Column(String(50), nullable=False)
    locale = Column(String(20), nullable=False)
    numero_pattern = Column(String(100), nullable=False)
    seed_version = Column(Integer, default=0, nullable=False)
    is_builtin = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    configs = relationship("PlanCompteConfig", back_populates="chart_registry", cascade="all, delete-orphan")


class ClasseComptable(Base):
    __tablename__ = "classes_comptables"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(Integer, nullable=False)          # 1–9 ; unicité scoped par plan
    libelle = Column(String(200), nullable=False)
    chart_of_accounts = Column(String(20), nullable=False, default=PlanComptable.PCG)

    comptes = relationship("CompteGeneral", back_populates="classe")


class CompteGeneral(Base):
    __tablename__ = "comptes_generaux"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(10), index=True, nullable=False)   # unicité scoped par plan
    libelle = Column(String(200), nullable=False)
    type = Column(SQLEnum(TypeCompteGeneral), nullable=False)
    classe_id = Column(Integer, ForeignKey("classes_comptables.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    chart_of_accounts = Column(String(20), nullable=False, default=PlanComptable.PCG)
    parent_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=True)
    niveau = Column(Integer, default=3, nullable=False)
    is_collectif = Column(Boolean, default=False, nullable=False)
    allow_manual_entry = Column(Boolean, default=True, nullable=False)
    system_role = Column(SQLEnum(SystemAccountRole), nullable=True)

    classe = relationship("ClasseComptable", back_populates="comptes")
    parent = relationship("CompteGeneral", remote_side=[id], back_populates="enfants")
    enfants = relationship("CompteGeneral", back_populates="parent")
    lignes_ecriture = relationship("LigneEcriture", back_populates="compte")
    tiers_client = relationship("Tiers", foreign_keys="Tiers.compte_client_id", back_populates="compte_client")
    tiers_fournisseur = relationship("Tiers", foreign_keys="Tiers.compte_fournisseur_id", back_populates="compte_fournisseur")
    plan_config_roles = relationship("PlanCompteConfig", back_populates="compte_general")


class TauxTVA(Base):
    __tablename__ = "taux_tva"

    id = Column(Integer, primary_key=True, index=True)
    taux = Column(Float, nullable=False)
    libelle = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


# ── Grand Livre (double-entry) ────────────────────────────────────────────────

class Journal(Base):
    __tablename__ = "journaux"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, index=True, nullable=False)
    libelle = Column(String(100), nullable=False)
    type = Column(SQLEnum(TypeJournal), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    ecritures = relationship("EcritureGrandLivre", back_populates="journal")


class EcritureGrandLivre(Base):
    __tablename__ = "ecritures_grand_livre"

    id = Column(Integer, primary_key=True, index=True)
    reference = Column(String(50), unique=True, index=True, nullable=False)
    date_ecriture = Column(DateTime(timezone=True), nullable=False)
    libelle = Column(Text, nullable=False)
    journal_id = Column(Integer, ForeignKey("journaux.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_locked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    journal = relationship("Journal", back_populates="ecritures")
    user = relationship("User", back_populates="ecritures_gl")
    lignes = relationship("LigneEcriture", back_populates="ecriture", cascade="all, delete-orphan")


class LigneEcriture(Base):
    __tablename__ = "lignes_ecriture"

    id = Column(Integer, primary_key=True, index=True)
    ecriture_id = Column(Integer, ForeignKey("ecritures_grand_livre.id"), nullable=False)
    compte_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=False)
    libelle = Column(String(200), nullable=True)
    debit = Column(Numeric(15, 2), default=0, nullable=False)
    credit = Column(Numeric(15, 2), default=0, nullable=False)
    lettre = Column(String(3), nullable=True, index=True)
    date_lettrage = Column(DateTime(timezone=True), nullable=True)

    ecriture = relationship("EcritureGrandLivre", back_populates="lignes")
    compte = relationship("CompteGeneral", back_populates="lignes_ecriture")
    rapprochement_bancaire = relationship("RapprochementBancaire", back_populates="ligne_ecriture", uselist=False)


# ── Tiers (clients & fournisseurs) ────────────────────────────────────────────

class Tiers(Base):
    __tablename__ = "tiers"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, index=True, nullable=False)
    raison_sociale = Column(String(200), nullable=False)
    type = Column(SQLEnum(TypeTiers), nullable=False)
    email = Column(String(255), nullable=True)
    telephone = Column(String(20), nullable=True)
    adresse = Column(Text, nullable=True)
    siret = Column(String(14), nullable=True)
    tva_intracom = Column(String(20), nullable=True)
    code_pays = Column(String(2), default="FR", nullable=False)
    compte_client_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=True)
    compte_fournisseur_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=True)
    compte_auxiliaire_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    compte_client = relationship("CompteGeneral", foreign_keys=[compte_client_id], back_populates="tiers_client")
    compte_fournisseur = relationship("CompteGeneral", foreign_keys=[compte_fournisseur_id], back_populates="tiers_fournisseur")
    compte_auxiliaire = relationship("CompteGeneral", foreign_keys=[compte_auxiliaire_id])
    factures = relationship("Facture", back_populates="tiers")


# ── Facturation ───────────────────────────────────────────────────────────────

class Facture(Base):
    __tablename__ = "factures"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(30), unique=True, index=True, nullable=False)
    type = Column(String(10), nullable=False)          # VENTE | ACHAT
    statut = Column(String(20), default="BROUILLON", nullable=False)  # BROUILLON|EMISE|PAYEE|ANNULEE
    tiers_id = Column(Integer, ForeignKey("tiers.id"), nullable=False)
    date_facture = Column(DateTime(timezone=True), nullable=False)
    date_echeance = Column(DateTime(timezone=True), nullable=True)
    reference_externe = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    total_ht = Column(Numeric(15, 2), default=0, nullable=False)
    total_tva = Column(Numeric(15, 2), default=0, nullable=False)
    total_ttc = Column(Numeric(15, 2), default=0, nullable=False)
    ecriture_gl_id = Column(Integer, ForeignKey("ecritures_grand_livre.id"), nullable=True)
    facture_recurrente_id = Column(Integer, ForeignKey("factures_recurrentes.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    tiers = relationship("Tiers", back_populates="factures")
    lignes = relationship("LigneFacture", back_populates="facture", cascade="all, delete-orphan")
    paiements = relationship("Paiement", back_populates="facture")
    ecriture_gl = relationship("EcritureGrandLivre", foreign_keys=[ecriture_gl_id])
    facture_recurrente = relationship("FactureRecurrente", back_populates="factures_generees")


class LigneFacture(Base):
    __tablename__ = "lignes_facture"

    id = Column(Integer, primary_key=True, index=True)
    facture_id = Column(Integer, ForeignKey("factures.id"), nullable=False)
    designation = Column(String(500), nullable=False)
    quantite = Column(Numeric(10, 4), nullable=False)
    prix_unitaire_ht = Column(Numeric(15, 4), nullable=False)
    montant_ht = Column(Numeric(15, 2), nullable=False)
    montant_tva = Column(Numeric(15, 2), default=0, nullable=False)
    montant_ttc = Column(Numeric(15, 2), nullable=False)
    taux_tva_id = Column(Integer, ForeignKey("taux_tva.id"), nullable=False)

    facture = relationship("Facture", back_populates="lignes")
    taux_tva = relationship("TauxTVA")


# ── Répartition Analytique ────────────────────────────────────────────────────

class RepartitionAnalytique(Base):
    __tablename__ = "repartitions_analytiques"

    id = Column(Integer, primary_key=True, index=True)
    ecriture_id = Column(Integer, ForeignKey("ecritures_analytiques.id"), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    ecriture = relationship("EcritureAnalytique")
    lignes = relationship("RepartitionLigne", back_populates="repartition", cascade="all, delete-orphan")


class RepartitionLigne(Base):
    __tablename__ = "repartition_lignes"

    id = Column(Integer, primary_key=True, index=True)
    repartition_id = Column(Integer, ForeignKey("repartitions_analytiques.id"), nullable=False)
    axe_id = Column(Integer, ForeignKey("axes_analytiques.id"), nullable=False)
    section_id = Column(Integer, ForeignKey("sections_analytiques.id"), nullable=True)
    pourcentage = Column(Numeric(5, 2), nullable=False)
    montant_reparti = Column(Numeric(15, 2), nullable=False)

    repartition = relationship("RepartitionAnalytique", back_populates="lignes")
    axe = relationship("AxeAnalytique")
    section = relationship("SectionAnalytique")


# ── Budget ────────────────────────────────────────────────────────────────────

class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    libelle = Column(String(200), nullable=False)
    exercice = Column(Integer, nullable=False)
    type = Column(String(20), default="ANNUEL", nullable=False)  # ANNUEL|TRIMESTRIEL|MENSUEL
    is_locked = Column(Boolean, default=False, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    lignes = relationship("LigneBudget", back_populates="budget", cascade="all, delete-orphan")
    revisions = relationship("RevisionBudget", back_populates="budget", cascade="all, delete-orphan")


class LigneBudget(Base):
    __tablename__ = "lignes_budget"

    id = Column(Integer, primary_key=True, index=True)
    budget_id = Column(Integer, ForeignKey("budgets.id"), nullable=False)
    compte_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=False)
    axe_id = Column(Integer, ForeignKey("axes_analytiques.id"), nullable=True)
    montant_prevu = Column(Numeric(15, 2), nullable=False)
    notes = Column(Text, nullable=True)

    budget = relationship("Budget", back_populates="lignes")
    compte = relationship("CompteGeneral")
    axe = relationship("AxeAnalytique")


class StatutRevisionBudget(str, enum.Enum):
    BROUILLON = "BROUILLON"
    VALIDEE = "VALIDEE"
    ANNULEE = "ANNULEE"


class ActionLigneRevision(str, enum.Enum):
    MODIFICATION = "MODIFICATION"
    AJOUT = "AJOUT"
    SUPPRESSION = "SUPPRESSION"


class RevisionBudget(Base):
    __tablename__ = "revisions_budget"

    id = Column(Integer, primary_key=True, index=True)
    budget_id = Column(Integer, ForeignKey("budgets.id"), nullable=False)
    numero = Column(String(50), nullable=False)
    libelle = Column(String(200), nullable=False)
    commentaire = Column(Text, nullable=True)
    statut = Column(String(20), default=StatutRevisionBudget.BROUILLON.value, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    validated_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    budget = relationship("Budget", back_populates="revisions")
    user = relationship("User")
    lignes = relationship("LigneRevisionBudget", back_populates="revision", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("budget_id", "numero", name="uq_revision_budget_numero"),)


class LigneRevisionBudget(Base):
    __tablename__ = "lignes_revision_budget"

    id = Column(Integer, primary_key=True, index=True)
    revision_id = Column(Integer, ForeignKey("revisions_budget.id"), nullable=False)
    ligne_budget_id = Column(Integer, ForeignKey("lignes_budget.id"), nullable=True)
    compte_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=False)
    axe_id = Column(Integer, ForeignKey("axes_analytiques.id"), nullable=True)
    montant_avant = Column(Numeric(15, 2), nullable=False)
    montant_apres = Column(Numeric(15, 2), nullable=False)
    action = Column(String(20), nullable=False)

    revision = relationship("RevisionBudget", back_populates="lignes")
    ligne_budget = relationship("LigneBudget")
    compte = relationship("CompteGeneral")
    axe = relationship("AxeAnalytique")


# ── Trésorerie ────────────────────────────────────────────────────────────────

class CompteBancaire(Base):
    __tablename__ = "comptes_bancaires"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, index=True, nullable=False)
    libelle = Column(String(200), nullable=False)
    iban = Column(String(34), nullable=True)
    bic = Column(String(11), nullable=True)
    compte_gl_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    compte_gl = relationship("CompteGeneral")
    transactions = relationship("TransactionBancaire", back_populates="compte_bancaire")


class ModeRapprochement(str, enum.Enum):
    AUTO = "AUTO"
    MANUEL = "MANUEL"


class TransactionBancaire(Base):
    __tablename__ = "transactions_bancaires"

    id = Column(Integer, primary_key=True, index=True)
    compte_bancaire_id = Column(Integer, ForeignKey("comptes_bancaires.id"), nullable=False)
    date_operation = Column(String(10), nullable=False)  # ISO date string
    date_valeur = Column(String(10), nullable=True)
    libelle = Column(String(500), nullable=False)
    montant = Column(Numeric(15, 2), nullable=False)
    sens = Column(String(6), nullable=False)  # DEBIT | CREDIT
    reference_banque = Column(String(100), nullable=True, index=True)
    is_reconciled = Column(Boolean, default=False, nullable=False)
    ecriture_gl_id = Column(Integer, ForeignKey("ecritures_grand_livre.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    compte_bancaire = relationship("CompteBancaire", back_populates="transactions")
    ecriture_gl = relationship("EcritureGrandLivre")
    rapprochement = relationship("RapprochementBancaire", back_populates="transaction", uselist=False)


class RapprochementBancaire(Base):
    """Pivot transaction bancaire ↔ ligne GL compte 512 (Option A TICKET-006)."""
    __tablename__ = "rapprochements_bancaires"
    __table_args__ = (
        UniqueConstraint("transaction_id", name="uq_rapprochement_transaction"),
        UniqueConstraint("ligne_ecriture_id", name="uq_rapprochement_ligne"),
    )

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions_bancaires.id"), nullable=False)
    ligne_ecriture_id = Column(Integer, ForeignKey("lignes_ecriture.id"), nullable=False)
    score = Column(Float, nullable=True)
    mode = Column(SQLEnum(ModeRapprochement), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    transaction = relationship("TransactionBancaire", back_populates="rapprochement")
    ligne_ecriture = relationship("LigneEcriture", back_populates="rapprochement_bancaire")
    user = relationship("User")


# ── Configuration des comptes système par plan ────────────────────────────────

class PlanCompteConfig(Base):
    __tablename__ = "plan_compte_config"
    __table_args__ = (
        UniqueConstraint("chart_registry_id", "role", name="uq_plan_compte_config_role"),
    )

    id = Column(Integer, primary_key=True, index=True)
    chart_registry_id = Column(Integer, ForeignKey("chart_registry.id"), nullable=False)
    role = Column(SQLEnum(PlanCompteRole), nullable=False)
    compte_general_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    chart_registry = relationship("ChartRegistry", back_populates="configs")
    compte_general = relationship("CompteGeneral", back_populates="plan_config_roles")


# ── Période Comptable ─────────────────────────────────────────────────────────

class PeriodeComptable(Base):
    __tablename__ = "periodes_comptables"

    id = Column(Integer, primary_key=True, index=True)
    libelle = Column(String(200), nullable=False)
    exercice = Column(Integer, nullable=False)
    mois_debut = Column(Integer, nullable=False)
    mois_fin = Column(Integer, nullable=False)
    is_closed = Column(Boolean, default=False, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    closed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


# ── Paiements ─────────────────────────────────────────────────────────────────

class ModePaiement(str, enum.Enum):
    VIREMENT = "VIREMENT"
    CHEQUE = "CHEQUE"
    ESPECES = "ESPECES"
    CB = "CB"


class Paiement(Base):
    __tablename__ = "paiements"

    id = Column(Integer, primary_key=True, index=True)
    facture_id = Column(Integer, ForeignKey("factures.id"), nullable=False)
    montant = Column(Numeric(15, 2), nullable=False)
    date_paiement = Column(DateTime(timezone=True), nullable=False)
    mode = Column(SQLEnum(ModePaiement), nullable=False, default=ModePaiement.VIREMENT)
    compte_bancaire_id = Column(Integer, ForeignKey("comptes_bancaires.id"), nullable=True)
    ecriture_gl_id = Column(Integer, ForeignKey("ecritures_grand_livre.id"), nullable=True)
    reference = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    facture = relationship("Facture", back_populates="paiements")
    compte_bancaire = relationship("CompteBancaire")
    ecriture_gl = relationship("EcritureGrandLivre")


# ── Répartition automatique (Epic 4) ──────────────────────────────────────────

class TypeCleRepartition(str, enum.Enum):
    FIXE = "FIXE"
    PROPORTIONNEL_SECTION = "PROPORTIONNEL_SECTION"


class ModeExecutionRepartition(str, enum.Enum):
    SIMULATION = "SIMULATION"
    EXECUTION = "EXECUTION"


class RegleRepartition(Base):
    __tablename__ = "regles_repartition"

    id = Column(Integer, primary_key=True, index=True)
    libelle = Column(String(200), nullable=False)
    type_cle = Column(SQLEnum(TypeCleRepartition), nullable=False)
    axe_cible_id = Column(Integer, ForeignKey("axes_analytiques.id"), nullable=True)
    compte_prefix = Column(String(20), nullable=True, default="6")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    axe_cible = relationship("AxeAnalytique", foreign_keys=[axe_cible_id])
    lignes = relationship(
        "RegleRepartitionLigne",
        back_populates="regle",
        cascade="all, delete-orphan",
        order_by="RegleRepartitionLigne.id",
    )
    executions = relationship("ExecutionRepartition", back_populates="regle")


class RegleRepartitionLigne(Base):
    __tablename__ = "regles_repartition_lignes"

    id = Column(Integer, primary_key=True, index=True)
    regle_id = Column(Integer, ForeignKey("regles_repartition.id"), nullable=False)
    axe_id = Column(Integer, ForeignKey("axes_analytiques.id"), nullable=False)
    section_id = Column(Integer, ForeignKey("sections_analytiques.id"), nullable=True)
    pourcentage = Column(Numeric(5, 2), nullable=True)
    poids = Column(Numeric(10, 2), nullable=True)

    regle = relationship("RegleRepartition", back_populates="lignes")
    axe = relationship("AxeAnalytique", foreign_keys=[axe_id])
    section = relationship("SectionAnalytique")


class ExecutionRepartition(Base):
    __tablename__ = "executions_repartition"

    id = Column(Integer, primary_key=True, index=True)
    regle_id = Column(Integer, ForeignKey("regles_repartition.id"), nullable=False)
    mode = Column(SQLEnum(ModeExecutionRepartition), nullable=False)
    date_debut = Column(DateTime(timezone=True), nullable=True)
    date_fin = Column(DateTime(timezone=True), nullable=True)
    nb_cibles = Column(Integer, default=0, nullable=False)
    nb_traitees = Column(Integer, default=0, nullable=False)
    nb_ignorees = Column(Integer, default=0, nullable=False)
    montant_total = Column(Numeric(15, 2), default=0, nullable=False)
    executed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    executed_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    warnings = Column(Text, nullable=True)

    regle = relationship("RegleRepartition", back_populates="executions")
    executed_by_user = relationship("User")
    lignes = relationship(
        "ExecutionRepartitionLigne",
        back_populates="execution",
        cascade="all, delete-orphan",
    )


class ExecutionRepartitionLigne(Base):
    __tablename__ = "execution_repartition_lignes"

    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("executions_repartition.id"), nullable=False)
    ecriture_source_id = Column(Integer, ForeignKey("ecritures_analytiques.id"), nullable=False)
    repartition_id = Column(Integer, ForeignKey("repartitions_analytiques.id"), nullable=True)
    montant_source = Column(Numeric(15, 2), nullable=False)
    detail = Column(Text, nullable=False)

    execution = relationship("ExecutionRepartition", back_populates="lignes")
    ecriture_source = relationship("EcritureAnalytique")
    repartition = relationship("RepartitionAnalytique")


# ── Exercice comptable & Clôture (Epic 5) ─────────────────────────────────────

class ExerciceStatut(str, enum.Enum):
    OUVERT = "OUVERT"
    EN_COURS_CLOTURE = "EN_COURS_CLOTURE"
    CLOS = "CLOS"


class ExerciceComptable(Base):
    __tablename__ = "exercices_comptables"

    id = Column(Integer, primary_key=True, index=True)
    annee = Column(Integer, nullable=False)
    date_debut = Column(DateTime(timezone=True), nullable=False)
    date_fin = Column(DateTime(timezone=True), nullable=False)
    statut = Column(SQLEnum(ExerciceStatut), nullable=False, default=ExerciceStatut.OUVERT)
    date_cloture = Column(DateTime(timezone=True), nullable=True)
    clos_par_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    resultat_net = Column(Numeric(15, 2), nullable=True)
    ecritures_resultat_generees = Column(Boolean, default=False, nullable=False)
    report_a_nouveau_genere = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    clos_par = relationship("User", foreign_keys=[clos_par_id])

    __table_args__ = (UniqueConstraint("annee", name="uq_exercice_annee"),)


# ── Avoirs (crédit notes) (Epic 5) ────────────────────────────────────────────

class AvoirStatut(str, enum.Enum):
    BROUILLON = "BROUILLON"
    EMIS = "EMIS"
    ANNULE = "ANNULE"


class Avoir(Base):
    __tablename__ = "avoirs"

    id = Column(Integer, primary_key=True, index=True)
    numero_avoir = Column(String(30), unique=True, index=True, nullable=False)
    facture_origine_id = Column(Integer, ForeignKey("factures.id"), nullable=False)
    tiers_id = Column(Integer, ForeignKey("tiers.id"), nullable=False)
    date_avoir = Column(DateTime(timezone=True), nullable=False)
    motif = Column(Text, nullable=False)
    montant_ht = Column(Numeric(15, 2), default=0, nullable=False)
    montant_tva = Column(Numeric(15, 2), default=0, nullable=False)
    montant_ttc = Column(Numeric(15, 2), default=0, nullable=False)
    statut = Column(SQLEnum(AvoirStatut), nullable=False, default=AvoirStatut.BROUILLON)
    ecriture_gl_id = Column(Integer, ForeignKey("ecritures_grand_livre.id"), nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    facture_origine = relationship("Facture", foreign_keys=[facture_origine_id])
    tiers = relationship("Tiers", foreign_keys=[tiers_id])
    ecriture_gl = relationship("EcritureGrandLivre", foreign_keys=[ecriture_gl_id])
    created_by = relationship("User", foreign_keys=[created_by_id])
    lignes = relationship(
        "LigneAvoir",
        back_populates="avoir",
        cascade="all, delete-orphan",
        order_by="LigneAvoir.id",
    )


class LigneAvoir(Base):
    __tablename__ = "lignes_avoir"

    id = Column(Integer, primary_key=True, index=True)
    avoir_id = Column(Integer, ForeignKey("avoirs.id"), nullable=False)
    designation = Column(String(500), nullable=False)
    quantite = Column(Numeric(10, 4), nullable=False)
    prix_unitaire_ht = Column(Numeric(15, 4), nullable=False)
    montant_ht = Column(Numeric(15, 2), nullable=False)
    montant_tva = Column(Numeric(15, 2), default=0, nullable=False)
    montant_ttc = Column(Numeric(15, 2), nullable=False)
    taux_tva_id = Column(Integer, ForeignKey("taux_tva.id"), nullable=True)

    avoir = relationship("Avoir", back_populates="lignes")
    taux_tva = relationship("TauxTVA")


# ── Relances clients (Epic 5) ─────────────────────────────────────────────────

class RelanceCanal(str, enum.Enum):
    EMAIL = "EMAIL"
    MANUEL = "MANUEL"


class RelanceStatut(str, enum.Enum):
    ENVOYEE = "ENVOYEE"
    ECHEC = "ECHEC"
    IGNOREE = "IGNOREE"


class RelanceClient(Base):
    __tablename__ = "relances_clients"

    id = Column(Integer, primary_key=True, index=True)
    tiers_id = Column(Integer, ForeignKey("tiers.id"), nullable=False)
    facture_id = Column(Integer, ForeignKey("factures.id"), nullable=False)
    date_relance = Column(DateTime(timezone=True), default=_now, nullable=False)
    niveau = Column(Integer, nullable=False, default=1)
    canal = Column(SQLEnum(RelanceCanal), nullable=False, default=RelanceCanal.EMAIL)
    statut = Column(SQLEnum(RelanceStatut), nullable=False, default=RelanceStatut.ENVOYEE)
    email_destinataire = Column(String(255), nullable=True)
    objet_email = Column(String(500), nullable=True)
    corps_email = Column(Text, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    tiers = relationship("Tiers", foreign_keys=[tiers_id])
    facture = relationship("Facture", foreign_keys=[facture_id])
    created_by = relationship("User", foreign_keys=[created_by_id])


# ── Catalogue articles (Epic 7) ───────────────────────────────────────────────

class TypeArticle(str, enum.Enum):
    PRODUIT = "PRODUIT"
    SERVICE = "SERVICE"


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), unique=True, index=True, nullable=False)
    designation = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(SQLEnum(TypeArticle), nullable=False, default=TypeArticle.SERVICE)
    prix_unitaire_ht = Column(Numeric(15, 4), nullable=False)
    taux_tva_id = Column(Integer, ForeignKey("taux_tva.id"), nullable=False)
    compte_produit_id = Column(Integer, ForeignKey("comptes_generaux.id"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    taux_tva = relationship("TauxTVA")
    compte_produit = relationship("CompteGeneral", foreign_keys=[compte_produit_id])


# ── Devis (Epic 7) ────────────────────────────────────────────────────────────

class DevisStatut(str, enum.Enum):
    BROUILLON = "BROUILLON"
    ENVOYE = "ENVOYE"
    ACCEPTE = "ACCEPTE"
    REFUSE = "REFUSE"
    EXPIRE = "EXPIRE"
    CONVERTI = "CONVERTI"


class Devis(Base):
    __tablename__ = "devis"

    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(30), unique=True, index=True, nullable=False)
    statut = Column(SQLEnum(DevisStatut), nullable=False, default=DevisStatut.BROUILLON)
    tiers_id = Column(Integer, ForeignKey("tiers.id"), nullable=False)
    date_devis = Column(DateTime(timezone=True), nullable=False)
    date_validite = Column(DateTime(timezone=True), nullable=False)
    notes = Column(Text, nullable=True)
    total_ht = Column(Numeric(15, 2), default=0, nullable=False)
    total_tva = Column(Numeric(15, 2), default=0, nullable=False)
    total_ttc = Column(Numeric(15, 2), default=0, nullable=False)
    facture_id = Column(Integer, ForeignKey("factures.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    tiers = relationship("Tiers", foreign_keys=[tiers_id])
    facture = relationship("Facture", foreign_keys=[facture_id])
    lignes = relationship("LigneDevis", back_populates="devis", cascade="all, delete-orphan")


class LigneDevis(Base):
    __tablename__ = "lignes_devis"

    id = Column(Integer, primary_key=True, index=True)
    devis_id = Column(Integer, ForeignKey("devis.id"), nullable=False)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=True)
    designation = Column(String(500), nullable=False)
    quantite = Column(Numeric(10, 4), nullable=False)
    prix_unitaire_ht = Column(Numeric(15, 4), nullable=False)
    montant_ht = Column(Numeric(15, 2), nullable=False)
    montant_tva = Column(Numeric(15, 2), default=0, nullable=False)
    montant_ttc = Column(Numeric(15, 2), nullable=False)
    taux_tva_id = Column(Integer, ForeignKey("taux_tva.id"), nullable=False)

    devis = relationship("Devis", back_populates="lignes")
    article = relationship("Article")
    taux_tva = relationship("TauxTVA")


# ── Factures récurrentes (Epic 7) ─────────────────────────────────────────────

class PeriodiciteRecurrence(str, enum.Enum):
    MENSUELLE = "MENSUELLE"
    TRIMESTRIELLE = "TRIMESTRIELLE"
    SEMESTRIELLE = "SEMESTRIELLE"
    ANNUELLE = "ANNUELLE"


class FactureRecurrente(Base):
    __tablename__ = "factures_recurrentes"

    id = Column(Integer, primary_key=True, index=True)
    libelle = Column(String(200), nullable=False)
    tiers_id = Column(Integer, ForeignKey("tiers.id"), nullable=False)
    periodicite = Column(SQLEnum(PeriodiciteRecurrence), nullable=False)
    jour_emission = Column(Integer, nullable=False, default=1)
    date_debut = Column(DateTime(timezone=True), nullable=False)
    date_fin = Column(DateTime(timezone=True), nullable=True)
    prochaine_emission = Column(DateTime(timezone=True), nullable=False, index=True)
    echeance_jours = Column(Integer, nullable=False, default=30)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    nb_factures_generees = Column(Integer, default=0, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    tiers = relationship("Tiers", foreign_keys=[tiers_id])
    lignes = relationship("LigneFactureRecurrente", back_populates="facture_recurrente", cascade="all, delete-orphan")
    factures_generees = relationship("Facture", back_populates="facture_recurrente")


class LigneFactureRecurrente(Base):
    __tablename__ = "lignes_facture_recurrente"

    id = Column(Integer, primary_key=True, index=True)
    facture_recurrente_id = Column(Integer, ForeignKey("factures_recurrentes.id"), nullable=False)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=True)
    designation = Column(String(500), nullable=False)
    quantite = Column(Numeric(10, 4), nullable=False)
    prix_unitaire_ht = Column(Numeric(15, 4), nullable=False)
    taux_tva_id = Column(Integer, ForeignKey("taux_tva.id"), nullable=False)

    facture_recurrente = relationship("FactureRecurrente", back_populates="lignes")
    article = relationship("Article")
    taux_tva = relationship("TauxTVA")


# ── Pièces jointes (Epic 7) ───────────────────────────────────────────────────

class EntitePieceJointe(str, enum.Enum):
    FACTURE = "FACTURE"
    ECRITURE_GL = "ECRITURE_GL"
    DEVIS = "DEVIS"
    AVOIR = "AVOIR"


class PieceJointe(Base):
    __tablename__ = "pieces_jointes"

    id = Column(Integer, primary_key=True, index=True)
    entite_type = Column(SQLEnum(EntitePieceJointe), nullable=False)
    entite_id = Column(Integer, nullable=False)
    nom_fichier = Column(String(255), nullable=False)
    nom_stockage = Column(String(64), unique=True, nullable=False)
    mime_type = Column(String(100), nullable=False)
    taille_octets = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    user = relationship("User", foreign_keys=[user_id])
