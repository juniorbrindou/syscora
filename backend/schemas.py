from datetime import datetime
from decimal import Decimal
from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel, EmailStr, field_validator, model_validator

from gl_validation import assert_ecriture_equilibree

from models import (
    ActionAudit, AvoirStatut, ExerciceStatut, PlanComptable, RelanceCanal,
    RelanceStatut, RoleEnum, SensEcriture, TypeAxe, TypeCompte,
    TypeCompteGeneral, TypeJournal, TypeTiers, PlanCompteRole, SystemAccountRole,
    TypeArticle,
)

T = TypeVar("T")


# ── Enveloppes de réponse standard ────────────────────────────────────────────

class PaginationMeta(BaseModel):
    total: int
    skip: int
    limit: int


class ErrorDetail(BaseModel):
    code: str
    detail: Optional[str] = None


class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = None


class PaginatedResponse(BaseModel, Generic[T]):
    success: bool = True
    data: List[T]
    meta: PaginationMeta
    message: Optional[str] = None


class ErrorResponse(BaseModel):
    success: bool = False
    data: None = None
    message: str
    error: Optional[ErrorDetail] = None
    trace_id: Optional[str] = None


# ── Auth ──────────────────────────────────────────────────────────────────────

class TenantInfo(BaseModel):
    slug: str
    name: str
    plan: str
    status: str


class TenantListResponse(BaseModel):
    """Retourné quand un user multi-tenant ne précise pas son tenant au login."""
    tenants: list[TenantInfo]


class LoginRequest(BaseModel):
    email: str
    password: str
    tenant_slug: Optional[str] = None


class SwitchTenantRequest(BaseModel):
    tenant_slug: str


class TenantInfoResponse(BaseModel):
    slug: str
    name: str
    plan: str
    status: str
    expires_at: Optional[datetime] = None


def _validate_password_strength(v: str | None) -> str | None:
    if v is None:
        return v
    if len(v) < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères")
    return v


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: Optional[str] = None
    role: RoleEnum = RoleEnum.COMPTABLE

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str | None) -> str | None:
        return _validate_password_strength(v)


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: RoleEnum
    is_active: bool
    is_email_verified: bool = False
    created_at: datetime
    permissions: Optional[List[str]] = None

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    user: UserResponse


class Token(BaseModel):
    """Conservé pour compatibilité interne / Bearer (tests)."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None


class ProfilePasswordChange(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        return _validate_password_strength(v)  # type: ignore[return-value]


# ── Permissions ──────────────────────────────────────────────────────────────

class PermissionOverride(BaseModel):
    permission: str
    granted: bool


class UserPermissionsResponse(BaseModel):
    user_id: int
    role: RoleEnum
    role_permissions: List[str]
    overrides: List[PermissionOverride]
    effective_permissions: List[str]


class UserPermissionsUpdate(BaseModel):
    overrides: List[PermissionOverride]


# ── Administration des Utilisateurs ───────────────────────────────────────────

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[RoleEnum] = None
    is_active: Optional[bool] = None


class PasswordReset(BaseModel):
    new_password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        return _validate_password_strength(v)  # type: ignore[return-value]


class VerifyEmailRequest(BaseModel):
    token: str
    new_password: Optional[str] = None

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str | None) -> str | None:
        return _validate_password_strength(v)


class ResendVerificationRequest(BaseModel):
    email: EmailStr


# ── Audit Log ─────────────────────────────────────────────────────────────────

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int]
    action: ActionAudit
    resource_type: str
    resource_id: Optional[str]
    details: Optional[str]
    ip_address: Optional[str]
    created_at: datetime
    user_email: Optional[str] = None

    model_config = {"from_attributes": True}


# ── Comptes analytiques ───────────────────────────────────────────────────────

class CompteCreate(BaseModel):
    code: str
    libelle: str
    type: TypeCompte = TypeCompte.CHARGE


class CompteUpdate(BaseModel):
    code: Optional[str] = None
    libelle: Optional[str] = None
    type: Optional[TypeCompte] = None
    is_active: Optional[bool] = None


class CompteResponse(BaseModel):
    id: int
    code: str
    libelle: str
    type: TypeCompte
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Axes analytiques ──────────────────────────────────────────────────────────

class AxeCreate(BaseModel):
    code: str
    libelle: str
    type: TypeAxe = TypeAxe.CENTRE_COUT


class AxeUpdate(BaseModel):
    code: Optional[str] = None
    libelle: Optional[str] = None
    type: Optional[TypeAxe] = None
    is_active: Optional[bool] = None


class AxeResponse(BaseModel):
    id: int
    code: str
    libelle: str
    type: TypeAxe
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Sections analytiques ──────────────────────────────────────────────────────

class SectionCreate(BaseModel):
    code: str
    libelle: str
    axe_id: int


class SectionUpdate(BaseModel):
    code: Optional[str] = None
    libelle: Optional[str] = None
    axe_id: Optional[int] = None
    is_active: Optional[bool] = None


class SectionResponse(BaseModel):
    id: int
    code: str
    libelle: str
    axe_id: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Écritures analytiques ─────────────────────────────────────────────────────

class EcritureCreate(BaseModel):
    date_ecriture: datetime
    libelle: str
    montant: float
    sens: SensEcriture
    devise: str = "EUR"
    compte_id: int
    axe_id: int

    @field_validator("montant")
    @classmethod
    def montant_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Le montant doit être strictement positif")
        return round(v, 2)

    @field_validator("devise")
    @classmethod
    def devise_upper(cls, v: str) -> str:
        v = v.strip().upper()
        if len(v) != 3:
            raise ValueError("La devise doit être un code ISO 3 lettres (ex: EUR)")
        return v


class EcritureResponse(BaseModel):
    id: int
    reference: str
    date_ecriture: datetime
    libelle: str
    montant: float
    sens: SensEcriture
    devise: str
    compte_id: int
    axe_id: int
    user_id: int
    created_at: datetime
    compte: Optional[CompteResponse] = None
    axe: Optional[AxeResponse] = None
    repartition_auto_execution_id: Optional[int] = None

    model_config = {"from_attributes": True}


# ── Dashboard ─────────────────────────────────────────────────────────────────

class KPIResponse(BaseModel):
    total_charges: float
    total_produits: float
    resultat: float
    nb_ecritures: int
    nb_comptes_mouvementes: int
    trend_charges: Optional[float] = None
    trend_produits: Optional[float] = None
    trend_resultat: Optional[float] = None
    trend_ecritures: Optional[float] = None


class RepartitionChargeItem(BaseModel):
    compte: str
    libelle: str
    montant: float


class DerniereEcritureItem(BaseModel):
    id: int
    reference: str
    date_ecriture: datetime
    libelle: str
    journal: str
    montant: float


class EvolutionItem(BaseModel):
    mois: str
    charges: float
    produits: float


# ── Menus ─────────────────────────────────────────────────────────────────────

class MenuOptions(BaseModel):
    can_read: bool = True
    can_write: bool = False
    can_delete: bool = False


class MenuItem(BaseModel):
    label: str
    uri: Optional[str] = None
    icon: str
    ref: str
    options: Optional[MenuOptions] = None
    sub_menu: Optional[list["MenuItem"]] = None


# ── Plan Comptable (PCG / SYSCOHADA) ─────────────────────────────────────────

class GlobalSettingResponse(BaseModel):
    key: str
    value: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class ParametresSocieteBase(BaseModel):
    nom: str
    adresse: str
    siret: Optional[str] = None
    tva_intracom: Optional[str] = None
    rccm: Optional[str] = None
    numero_contribuable: Optional[str] = None
    pays: Optional[str] = None
    devise: Optional[str] = None
    logo_url: Optional[str] = None
    logo_icon_url: Optional[str] = None
    favicon_url: Optional[str] = None

    @field_validator("siret")
    @classmethod
    def siret_format(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        cleaned = v.replace(" ", "")
        if len(cleaned) != 14 or not cleaned.isdigit():
            raise ValueError("Le SIRET doit contenir exactement 14 chiffres")
        return cleaned

    @field_validator("pays", "devise")
    @classmethod
    def code_majuscule(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().upper() if v and v.strip() else None


class ParametresSocieteUpdate(ParametresSocieteBase):
    pass


class ParametresSocieteResponse(ParametresSocieteBase):
    id: int
    updated_at: datetime

    model_config = {"from_attributes": True}


class SocieteContexte(BaseModel):
    """Contexte régional de la société (devise, pays, plan) pour l'affichage."""
    devise: str
    symbole: str
    decimales: int
    pays: str
    plan_comptable: str


class BrandInfo(BaseModel):
    """Identité publique minimale (nom) — utilisée sur les pages non authentifiées."""
    nom: str


class PlanComptableResponse(BaseModel):
    plan: PlanComptable
    libelle: str
    version: Optional[str] = None
    locale: Optional[str] = None
    numero_pattern: Optional[str] = None
    seed_version: Optional[int] = None


class PlanComptableUpdate(BaseModel):
    plan: PlanComptable


class ClasseComptableResponse(BaseModel):
    id: int
    numero: int
    libelle: str
    chart_of_accounts: PlanComptable

    model_config = {"from_attributes": True}


class CompteGeneralCreate(BaseModel):
    numero: str
    libelle: str
    type: TypeCompteGeneral
    classe_id: int
    chart_of_accounts: Optional[PlanComptable] = None  # None → hérite du plan actif
    parent_id: Optional[int] = None
    niveau: Optional[int] = 3
    is_collectif: bool = False
    allow_manual_entry: bool = True
    system_role: Optional[SystemAccountRole] = None


class CompteGeneralUpdate(BaseModel):
    libelle: Optional[str] = None
    type: Optional[TypeCompteGeneral] = None
    is_active: Optional[bool] = None
    parent_id: Optional[int] = None
    niveau: Optional[int] = None
    is_collectif: Optional[bool] = None
    allow_manual_entry: Optional[bool] = None
    system_role: Optional[SystemAccountRole] = None


class CompteGeneralResponse(BaseModel):
    id: int
    numero: str
    libelle: str
    type: TypeCompteGeneral
    classe_id: int
    is_active: bool
    created_at: datetime
    chart_of_accounts: PlanComptable
    parent_id: Optional[int] = None
    niveau: int
    is_collectif: bool
    allow_manual_entry: bool
    system_role: Optional[SystemAccountRole] = None
    classe: Optional[ClasseComptableResponse] = None

    model_config = {"from_attributes": True}


class TauxTVACreate(BaseModel):
    taux: float
    libelle: str

    @field_validator("taux")
    @classmethod
    def taux_valid(cls, v: float) -> float:
        if v < 0 or v > 100:
            raise ValueError("Le taux de TVA doit être entre 0 et 100")
        return round(v, 2)


class TauxTVAResponse(BaseModel):
    id: int
    taux: float
    libelle: str
    is_active: bool

    model_config = {"from_attributes": True}


class PlanCompteConfigItemResponse(BaseModel):
    id: int
    role: PlanCompteRole
    chart_code: PlanComptable
    compte_general_id: int
    numero: str
    libelle: str


class PlanCompteConfigResponse(BaseModel):
    plan: PlanComptable
    items: List[PlanCompteConfigItemResponse]


# ── Grand Livre (double-entry) ────────────────────────────────────────────────

class JournalCreate(BaseModel):
    code: str
    libelle: str
    type: TypeJournal


class JournalUpdate(BaseModel):
    libelle: Optional[str] = None
    is_active: Optional[bool] = None


class JournalResponse(BaseModel):
    id: int
    code: str
    libelle: str
    type: TypeJournal
    is_active: bool

    model_config = {"from_attributes": True}


class LigneEcritureCreate(BaseModel):
    compte_id: int
    libelle: Optional[str] = None
    debit: Decimal = Decimal("0.00")
    credit: Decimal = Decimal("0.00")

    @field_validator("debit", "credit", mode="before")
    @classmethod
    def round_montant(cls, v) -> Decimal:
        return round(Decimal(str(v)), 2)

    @model_validator(mode="after")
    def check_debit_credit_exclusifs(self):
        if self.debit < 0 or self.credit < 0:
            raise ValueError("Les montants débit et crédit ne peuvent pas être négatifs")
        if self.debit > 0 and self.credit > 0:
            raise ValueError("Une ligne ne peut pas avoir un débit et un crédit simultanés")
        return self


class LigneEcritureResponse(BaseModel):
    id: int
    compte_id: int
    libelle: Optional[str]
    debit: Decimal
    credit: Decimal
    compte: Optional[CompteGeneralResponse] = None

    model_config = {"from_attributes": True}


class EcritureGLCreate(BaseModel):
    date_ecriture: datetime
    libelle: str
    journal_id: int
    lignes: List[LigneEcritureCreate]

    @model_validator(mode="after")
    def check_equilibre(self):
        assert_ecriture_equilibree(self.lignes)
        return self


class EcritureGLResponse(BaseModel):
    id: int
    reference: str
    date_ecriture: datetime
    libelle: str
    journal_id: int
    user_id: int
    is_locked: bool
    created_at: datetime
    facture_id: Optional[int] = None
    annulee_par: Optional[str] = None
    est_annulation: bool = False
    origine: Optional[str] = None  # document qui a généré l'écriture (« une facture »…), sinon None
    journal: Optional[JournalResponse] = None
    lignes: List[LigneEcritureResponse] = []

    model_config = {"from_attributes": True}


# ── Tiers ─────────────────────────────────────────────────────────────────────

class TiersCreate(BaseModel):
    code: str
    raison_sociale: str
    type: TypeTiers
    email: Optional[str] = None
    telephone: Optional[str] = None
    adresse: Optional[str] = None
    siret: Optional[str] = None
    tva_intracom: Optional[str] = None
    code_pays: str = "FR"
    compte_client_id: Optional[int] = None
    compte_fournisseur_id: Optional[int] = None

    @field_validator("siret")
    @classmethod
    def siret_format(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.replace(" ", "")
            if len(v) != 14 or not v.isdigit():
                raise ValueError("Le SIRET doit contenir exactement 14 chiffres")
        return v


class TiersUpdate(BaseModel):
    raison_sociale: Optional[str] = None
    type: Optional[TypeTiers] = None
    email: Optional[str] = None
    telephone: Optional[str] = None
    adresse: Optional[str] = None
    siret: Optional[str] = None
    tva_intracom: Optional[str] = None
    code_pays: Optional[str] = None
    compte_client_id: Optional[int] = None
    compte_fournisseur_id: Optional[int] = None
    is_active: Optional[bool] = None


class TiersResponse(BaseModel):
    id: int
    code: str
    raison_sociale: str
    type: TypeTiers
    email: Optional[str]
    telephone: Optional[str]
    adresse: Optional[str]
    siret: Optional[str]
    tva_intracom: Optional[str] = None
    code_pays: str = "FR"
    compte_client_id: Optional[int]
    compte_fournisseur_id: Optional[int]
    compte_auxiliaire_id: Optional[int] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Révisions budgétaires ─────────────────────────────────────────────────────

class LigneRevisionCreate(BaseModel):
    ligne_budget_id: Optional[int] = None
    compte_id: int
    axe_id: Optional[int] = None
    montant_apres: Decimal
    action: str

    @field_validator("action")
    @classmethod
    def action_valid(cls, v: str) -> str:
        if v not in ("MODIFICATION", "AJOUT", "SUPPRESSION"):
            raise ValueError("L'action doit être MODIFICATION, AJOUT ou SUPPRESSION")
        return v


class RevisionBudgetCreate(BaseModel):
    libelle: str
    commentaire: Optional[str] = None
    lignes: List["LigneRevisionCreate"]


class LigneRevisionResponse(BaseModel):
    id: int
    revision_id: int
    ligne_budget_id: Optional[int]
    compte_id: int
    axe_id: Optional[int]
    montant_avant: Decimal
    montant_apres: Decimal
    action: str

    model_config = {"from_attributes": True}


class RevisionBudgetResponse(BaseModel):
    id: int
    budget_id: int
    numero: str
    libelle: str
    commentaire: Optional[str]
    statut: str
    user_id: int
    validated_at: Optional[datetime]
    created_at: datetime
    lignes: List[LigneRevisionResponse] = []

    model_config = {"from_attributes": True}


# ── Exercice comptable & Clôture (Epic 5) ─────────────────────────────────────

class ExerciceComptableCreate(BaseModel):
    annee: int
    date_debut: datetime
    date_fin: datetime


class ExerciceComptableUpdate(BaseModel):
    date_debut: Optional[datetime] = None
    date_fin: Optional[datetime] = None


class ExerciceComptableRead(BaseModel):
    id: int
    annee: int
    date_debut: datetime
    date_fin: datetime
    statut: ExerciceStatut
    date_cloture: Optional[datetime]
    clos_par_id: Optional[int]
    resultat_net: Optional[Decimal]
    ecritures_resultat_generees: bool
    report_a_nouveau_genere: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PreviewClotureResponse(BaseModel):
    resultat_net: Decimal
    total_charges: Decimal
    total_produits: Decimal
    nb_ecritures_charges: int
    nb_ecritures_produits: int
    warnings: List[str]


# ── Avoirs (Epic 5) ───────────────────────────────────────────────────────────

class LigneAvoirCreate(BaseModel):
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal
    taux_tva_id: Optional[int] = None


class LigneAvoirRead(BaseModel):
    id: int
    avoir_id: int
    designation: str
    quantite: Decimal
    prix_unitaire_ht: Decimal
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal
    taux_tva_id: Optional[int]

    model_config = {"from_attributes": True}


class AvoirCreate(BaseModel):
    facture_origine_id: int
    date_avoir: datetime
    motif: str
    lignes: List[LigneAvoirCreate]


class AvoirUpdate(BaseModel):
    date_avoir: Optional[datetime] = None
    motif: Optional[str] = None
    lignes: Optional[List[LigneAvoirCreate]] = None


class AvoirRead(BaseModel):
    id: int
    numero_avoir: str
    facture_origine_id: int
    tiers_id: int
    date_avoir: datetime
    motif: str
    montant_ht: Decimal
    montant_tva: Decimal
    montant_ttc: Decimal
    statut: AvoirStatut
    ecriture_gl_id: Optional[int]
    created_by_id: int
    created_at: datetime
    updated_at: datetime
    lignes: List[LigneAvoirRead] = []

    model_config = {"from_attributes": True}


# ── Relances clients (Epic 5) ─────────────────────────────────────────────────

class RelanceClientCreate(BaseModel):
    facture_id: int
    niveau: int
    canal: RelanceCanal = RelanceCanal.EMAIL
    email_destinataire: Optional[str] = None
    objet_email: Optional[str] = None
    corps_email: Optional[str] = None


class RelanceClientRead(BaseModel):
    id: int
    tiers_id: int
    facture_id: int
    date_relance: datetime
    niveau: int
    canal: RelanceCanal
    statut: RelanceStatut
    email_destinataire: Optional[str]
    objet_email: Optional[str]
    corps_email: Optional[str]
    created_by_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class FactureRetardInfo(BaseModel):
    facture_id: int
    numero: str
    tiers_id: int
    tiers_nom: str
    tiers_email: Optional[str]
    montant_ttc: Decimal
    date_echeance: datetime
    jours_retard: int
    nb_relances_anterieures: int


# ── Rapports analytiques (TICKET-122 / 123 / 124) ────────────────────────────

class PnlLigne(BaseModel):
    axe_id: Optional[int] = None
    axe_code: Optional[str] = None
    axe_nom: Optional[str] = None
    compte_id: int
    compte_code: str
    compte_nom: str
    compte_type: str
    total_debit: Decimal
    total_credit: Decimal
    charges: Decimal
    produits: Decimal
    solde: Decimal


class PnlTotaux(BaseModel):
    total_charges: Decimal
    total_produits: Decimal
    resultat_net: Decimal


class PnlAnalytiqueData(BaseModel):
    date_debut: datetime
    date_fin: datetime
    lignes: List[PnlLigne]
    totaux: PnlTotaux
    nb_ecritures: int


class PnlAnalytiqueResponse(BaseModel):
    model_config = {"from_attributes": True}
    data: PnlAnalytiqueData


class BalanceAnalytiqueLigne(BaseModel):
    compte_id: int
    compte_code: str
    compte_nom: str
    compte_type: str
    axe_id: Optional[int] = None
    axe_code: Optional[str] = None
    solde_debit_cumul: Decimal
    solde_credit_cumul: Decimal
    solde_net: Decimal
    nb_ecritures: int


class BalanceTotaux(BaseModel):
    total_debit: Decimal
    total_credit: Decimal
    equilibre: bool


class BalanceAnalytiqueData(BaseModel):
    lignes: List[BalanceAnalytiqueLigne]
    totaux: BalanceTotaux


class BalanceAnalytiqueResponse(BaseModel):
    data: BalanceAnalytiqueData


class BudgetReelCompte(BaseModel):
    compte_code: str
    compte_nom: str
    prevu: Optional[Decimal]
    realise: Decimal
    ecart: Optional[Decimal]


class BudgetReelPeriode(BaseModel):
    label: str
    date_debut: datetime
    date_fin: datetime
    prevu: Optional[Decimal]
    realise: Decimal
    ecart: Optional[Decimal]
    taux_realisation: Optional[float]
    comptes: List[BudgetReelCompte]


class BudgetReelCumul(BaseModel):
    prevu: Optional[Decimal]
    realise: Decimal
    ecart: Optional[Decimal]
    taux_realisation: Optional[float]


class BudgetReelData(BaseModel):
    annee: int
    budget_nom: Optional[str]
    periodes: List[BudgetReelPeriode]
    cumul: BudgetReelCumul


class BudgetReelMultiPeriodesResponse(BaseModel):
    data: BudgetReelData


class EvolutionPeriode(BaseModel):
    label: str
    date_debut: datetime
    date_fin: datetime
    realise_n: Decimal
    realise_n1: Decimal
    ecart: Decimal
    variation_pct: Optional[float]


class EvolutionNn1Data(BaseModel):
    annee: int
    periodes: List[EvolutionPeriode]


class EvolutionNn1Response(BaseModel):
    data: EvolutionNn1Data


# ── Articles (Epic 7) ─────────────────────────────────────────────────────────

class ArticleCreate(BaseModel):
    code: str
    designation: str
    description: Optional[str] = None
    type: TypeArticle = TypeArticle.SERVICE
    prix_unitaire_ht: Decimal
    taux_tva_id: int
    compte_produit_id: Optional[int] = None

    @field_validator("code")
    @classmethod
    def code_non_vide(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("Le code article est requis")
        if len(v) > 30:
            raise ValueError("Le code article ne peut dépasser 30 caractères")
        return v

    @field_validator("prix_unitaire_ht")
    @classmethod
    def prix_positif(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("Le prix unitaire HT doit être positif ou nul")
        return v


class ArticleUpdate(BaseModel):
    designation: Optional[str] = None
    description: Optional[str] = None
    type: Optional[TypeArticle] = None
    prix_unitaire_ht: Optional[Decimal] = None
    taux_tva_id: Optional[int] = None
    compte_produit_id: Optional[int] = None
    is_active: Optional[bool] = None

    @field_validator("prix_unitaire_ht")
    @classmethod
    def prix_positif(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v < 0:
            raise ValueError("Le prix unitaire HT doit être positif ou nul")
        return v


class ArticleResponse(BaseModel):
    id: int
    code: str
    designation: str
    description: Optional[str]
    type: TypeArticle
    prix_unitaire_ht: Decimal
    taux_tva_id: int
    compte_produit_id: Optional[int]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
