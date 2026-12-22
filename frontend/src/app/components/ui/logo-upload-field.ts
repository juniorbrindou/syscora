import { Component, ElementRef, Input, OnInit, ViewChild, inject, signal } from '@angular/core';
import { AdminApiService, LogoVariant } from '../../services/api/admin-api.service';
import { getApiErrorMessage } from '../../utils/api-error';

const ALLOWED_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'image/svg+xml', 'image/x-icon', 'image/vnd.microsoft.icon'];
const MAX_SIZE = 2 * 1024 * 1024;

@Component({
  selector: 'app-logo-upload-field',
  standalone: true,
  template: `
    <div class="logo-section">
      <label class="section-label">{{ label }}</label>
      <div class="logo-area">
        @if (hasLogo()) {
          <img class="logo-preview" [src]="logoSrc()" [alt]="label" (error)="onImgError()" />
        } @else {
          <div class="logo-placeholder">
            <span class="logo-icon">🏢</span>
            <span class="logo-hint">Aucun logo</span>
          </div>
        }
        <div class="logo-actions">
          <button class="btn btn-secondary btn-sm" (click)="fileInput.click()" [disabled]="uploading()">
            {{ uploading() ? 'Envoi…' : (hasLogo() ? 'Changer' : 'Importer') }}
          </button>
          @if (hasLogo()) {
            <button class="btn btn-danger btn-sm" (click)="remove()" [disabled]="uploading()">Supprimer</button>
          }
          <span class="logo-hint-small">{{ hint }}</span>
        </div>
      </div>
      <input
        #fileInput
        type="file"
        [attr.accept]="acceptTypes"
        style="display:none"
        (change)="onFileSelected($event)"
      />
      @if (error()) {
        <div class="alert-error-inline">{{ error() }}</div>
      }
    </div>
  `,
  styles: [`
    .logo-section { margin-bottom: 1rem; }
    .section-label { font-size: 0.8rem; font-weight: 600; display: block; margin-bottom: 0.5rem; }
    .logo-area { display: flex; align-items: center; gap: 1.25rem; flex-wrap: wrap; }
    .logo-preview { height: 80px; max-width: 240px; object-fit: contain; border: 1px solid var(--border-light); border-radius: 4px; padding: 0.25rem; background: var(--bg-hover); }
    .logo-placeholder { width: 120px; height: 80px; border: 2px dashed var(--border-color); border-radius: 4px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.25rem; background: var(--bg-hover); }
    .logo-icon { font-size: 1.5rem; }
    .logo-hint { font-size: 0.7rem; color: var(--text-tertiary); }
    .logo-hint-small { font-size: 0.72rem; color: var(--text-tertiary); align-self: center; }
    .logo-actions { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-weight: 500; }
    .btn-sm { padding: 0.35rem 0.75rem; font-size: 0.82rem; }
    .btn-secondary { background: var(--border-light); color: var(--text-primary); }
    .btn-danger { background: var(--danger-bg); color: var(--danger); }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert-error-inline { margin-top: 0.5rem; padding: 0.5rem 0.75rem; background: var(--danger-bg); border-left: 4px solid var(--danger); color: var(--danger); border-radius: 4px; font-size: 0.82rem; }
  `],
})
export class LogoUploadFieldComponent implements OnInit {
  private adminApi = inject(AdminApiService);

  @Input({ required: true }) label = '';
  @Input({ required: true }) variant!: LogoVariant;
  @Input() hint = 'PNG, JPG, WEBP, SVG — max 2 Mo';
  @Input() acceptTypes = 'image/png,image/jpeg,image/webp,image/svg+xml';
  @Input() initialHasLogo = false;

  @ViewChild('fileInput') fileInputRef!: ElementRef<HTMLInputElement>;

  hasLogo = signal(false);
  uploading = signal(false);
  error = signal('');
  cacheBuster = signal(Date.now());

  ngOnInit(): void {
    this.hasLogo.set(this.initialHasLogo);
  }

  logoSrc(): string {
    return `/api/parametres-societe/${this.variant}?v=${this.cacheBuster()}`;
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    input.value = '';

    if (!ALLOWED_TYPES.includes(file.type)) {
      this.error.set('Format non supporté.');
      return;
    }
    if (file.size > MAX_SIZE) {
      this.error.set('Le fichier ne doit pas dépasser 2 Mo.');
      return;
    }

    this.uploading.set(true);
    this.error.set('');

    this.adminApi.uploadLogoSociete(file, this.variant).subscribe({
      next: () => {
        this.hasLogo.set(true);
        this.cacheBuster.set(Date.now());
        this.uploading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, "Erreur lors de l'envoi."));
        this.uploading.set(false);
      },
    });
  }

  onImgError(): void {
    this.hasLogo.set(false);
  }

  remove(): void {
    this.uploading.set(true);
    this.error.set('');
    this.adminApi.deleteLogoSociete(this.variant).subscribe({
      next: () => {
        this.hasLogo.set(false);
        this.uploading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Erreur lors de la suppression.'));
        this.uploading.set(false);
      },
    });
  }
}
