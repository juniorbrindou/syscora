import { Component, ElementRef, OnInit, ViewChild, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AdminApiService } from '../../services/api/admin-api.service';
import { ParametresSociete, ParametresSocieteUpdate } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

const LOGO_URL = '/api/parametres-societe/logo';
const ALLOWED_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'image/svg+xml'];
const MAX_SIZE = 2 * 1024 * 1024;

@Component({
  selector: 'app-parametres-societe',
  standalone: true,
  imports: [FormsModule],
  template: `
    <div class="page-header">
      <div>
        <h1>Paramètres société</h1>
        <p class="subtitle">Identité légale affichée sur les documents (PDF factures, etc.)</p>
      </div>
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }
    @if (success()) {
      <div class="alert-success">{{ success() }}</div>
    }

    <div class="card">
      @if (loading()) {
        <p class="empty">Chargement…</p>
      } @else {
        <!-- Logo -->
        <div class="logo-section">
          <label class="section-label">Logo société</label>
          <div class="logo-area">
            @if (hasLogo()) {
              <img
                class="logo-preview"
                [src]="logoSrc()"
                alt="Logo société"
                (error)="onImgError()"
              />
            } @else {
              <div class="logo-placeholder">
                <span class="logo-icon">🏢</span>
                <span class="logo-hint">Aucun logo</span>
              </div>
            }
            <div class="logo-actions">
              <button class="btn btn-secondary btn-sm" (click)="fileInput.click()" [disabled]="uploadingLogo()">
                {{ uploadingLogo() ? 'Envoi…' : (hasLogo() ? 'Changer' : 'Importer un logo') }}
              </button>
              @if (hasLogo()) {
                <button class="btn btn-danger btn-sm" (click)="removeLogo()" [disabled]="uploadingLogo()">
                  Supprimer
                </button>
              }
              <span class="logo-hint-small">PNG, JPG, WEBP, SVG — max 2 Mo</span>
            </div>
          </div>
          <input
            #fileInput
            type="file"
            accept="image/png,image/jpeg,image/webp,image/svg+xml"
            style="display:none"
            (change)="onFileSelected($event)"
          />
        </div>

        <hr class="divider" />

        <div class="form-grid">
          <div class="form-group full">
            <label>Raison sociale *</label>
            <input class="form-control" [(ngModel)]="form.nom" />
          </div>
          <div class="form-group full">
            <label>Adresse *</label>
            <textarea class="form-control" rows="3" [(ngModel)]="form.adresse"></textarea>
          </div>
          <div class="form-group">
            <label data-tooltip="Numéro d'identification à 14 chiffres. Apparaît sur vos documents officiels.">SIRET *</label>
            <input class="form-control" [(ngModel)]="form.siret" maxlength="14" />
          </div>
          <div class="form-group">
            <label data-tooltip="Numéro d'identification fiscal. Requis pour les facturations.">TVA intracommunautaire *</label>
            <input class="form-control" [(ngModel)]="form.tva_intracom" />
          </div>
        </div>
        <div class="actions">
          <button class="btn btn-primary" (click)="save()" [disabled]="saving() || !isValid()">
            {{ saving() ? 'Enregistrement…' : 'Enregistrer' }}
          </button>
        </div>
      }
    </div>
  `,
  styles: [`
    .page-header { margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: #6b7280; font-size: 0.85rem; }
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .section-label { font-size: 0.8rem; font-weight: 600; display: block; margin-bottom: 0.5rem; }
    .logo-section { margin-bottom: 1rem; }
    .logo-area { display: flex; align-items: center; gap: 1.25rem; flex-wrap: wrap; }
    .logo-preview { height: 80px; max-width: 240px; object-fit: contain; border: 1px solid #e5e7eb; border-radius: 6px; padding: 0.25rem; background: #f9fafb; }
    .logo-placeholder { width: 120px; height: 80px; border: 2px dashed #d1d5db; border-radius: 6px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.25rem; background: #f9fafb; }
    .logo-icon { font-size: 1.5rem; }
    .logo-hint { font-size: 0.7rem; color: #9ca3af; }
    .logo-hint-small { font-size: 0.72rem; color: #9ca3af; align-self: center; }
    .logo-actions { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .divider { border: none; border-top: 1px solid #e5e7eb; margin: 1.25rem 0; }
    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.35rem; }
    .form-group.full { grid-column: 1 / -1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; }
    .form-control { border: 1px solid #d1d5db; border-radius: 6px; padding: 0.5rem 0.65rem; width: 100%; box-sizing: border-box; font-family: inherit; }
    .actions { margin-top: 1.25rem; display: flex; justify-content: flex-end; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-weight: 500; }
    .btn-sm { padding: 0.35rem 0.75rem; font-size: 0.82rem; }
    .btn-primary { background: #6366f1; color: white; }
    .btn-secondary { background: #e5e7eb; color: #374151; }
    .btn-danger { background: #fee2e2; color: #dc2626; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #fee2e2; border-left: 4px solid #ef4444; color: #991b1b; border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #d1fae5; border-left: 4px solid #22c55e; color: #065f46; border-radius: 4px; }
    .empty { color: #6b7280; text-align: center; padding: 1rem; }
    @media (max-width: 640px) { .form-grid { grid-template-columns: 1fr; } }
  `],
})
export class ParametresSocietePage implements OnInit {
  private adminApi = inject(AdminApiService);

  @ViewChild('fileInput') fileInputRef!: ElementRef<HTMLInputElement>;

  loading = signal(true);
  saving = signal(false);
  uploadingLogo = signal(false);
  error = signal('');
  success = signal('');
  hasLogo = signal(false);
  cacheBuster = signal(Date.now());
  form: ParametresSocieteUpdate = this.emptyForm();

  logoSrc(): string {
    return `${LOGO_URL}?v=${this.cacheBuster()}`;
  }

  ngOnInit(): void {
    this.adminApi.getParametresSociete().subscribe({
      next: (p) => {
        this.form = {
          nom: p.nom,
          adresse: p.adresse,
          siret: p.siret,
          tva_intracom: p.tva_intracom,
          logo_url: p.logo_url ?? null,
        };
        this.hasLogo.set(!!p.logo_url);
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les paramètres.'));
        this.loading.set(false);
      },
    });
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    input.value = '';

    if (!ALLOWED_TYPES.includes(file.type)) {
      this.error.set('Format non supporté. Utilisez PNG, JPG, WEBP ou SVG.');
      return;
    }
    if (file.size > MAX_SIZE) {
      this.error.set('Le logo ne doit pas dépasser 2 Mo.');
      return;
    }

    this.uploadingLogo.set(true);
    this.error.set('');
    this.success.set('');

    this.adminApi.uploadLogoSociete(file).subscribe({
      next: (p) => {
        this.hasLogo.set(!!p.logo_url);
        this.cacheBuster.set(Date.now());
        this.success.set('Logo mis à jour.');
        this.uploadingLogo.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, "Erreur lors de l'envoi du logo."));
        this.uploadingLogo.set(false);
      },
    });
  }

  onImgError(): void {
    this.hasLogo.set(false);
  }

  removeLogo(): void {
    this.uploadingLogo.set(true);
    this.error.set('');
    this.success.set('');
    this.adminApi.deleteLogoSociete().subscribe({
      next: () => {
        this.hasLogo.set(false);
        this.form.logo_url = null;
        this.success.set('Logo supprimé.');
        this.uploadingLogo.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Erreur lors de la suppression du logo.'));
        this.uploadingLogo.set(false);
      },
    });
  }

  isValid(): boolean {
    return !!(this.form.nom?.trim() && this.form.adresse?.trim() && this.form.siret?.trim() && this.form.tva_intracom?.trim());
  }

  save(): void {
    if (!this.isValid()) return;
    this.saving.set(true);
    this.error.set('');
    this.success.set('');
    const payload: ParametresSocieteUpdate = { ...this.form };
    this.adminApi.updateParametresSociete(payload).subscribe({
      next: () => {
        this.success.set('Paramètres enregistrés avec succès.');
        this.saving.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, "Erreur lors de l'enregistrement."));
        this.saving.set(false);
      },
    });
  }

  private emptyForm(): ParametresSocieteUpdate {
    return { nom: '', adresse: '', siret: '', tva_intracom: '', logo_url: null };
  }
}
