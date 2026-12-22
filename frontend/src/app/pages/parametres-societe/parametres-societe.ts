import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AdminApiService } from '../../services/api/admin-api.service';
import { LogoUploadFieldComponent } from '../../components/ui/logo-upload-field';
import { ParametresSocieteUpdate } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';
import { DeviseService } from '../../shared/devise/devise.service';

@Component({
  selector: 'app-parametres-societe',
  standalone: true,
  imports: [FormsModule, LogoUploadFieldComponent],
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
        <app-logo-upload-field
          label="Logo complet (page de login)"
          variant="logo"
          hint="PNG, JPG, WEBP, SVG — max 2 Mo"
          [initialHasLogo]="initialHasLogo"
        />
        <app-logo-upload-field
          label="Logo court (icône, menu réduit)"
          variant="logo-icon"
          hint="Souvent une seule lettre — PNG, JPG, WEBP, SVG — max 2 Mo"
          [initialHasLogo]="initialHasLogoIcon"
        />
        <app-logo-upload-field
          label="Favicon (onglet du navigateur)"
          variant="favicon"
          hint="ICO ou PNG carré — max 2 Mo"
          acceptTypes="image/x-icon,image/vnd.microsoft.icon,image/png"
          [initialHasLogo]="initialHasFavicon"
        />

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
            <label>Pays</label>
            <select class="form-control" [ngModel]="form.pays" (ngModelChange)="onPaysChange($event)">
              @for (p of pays; track p.code) { <option [value]="p.code">{{ p.nom }}</option> }
            </select>
          </div>
          <div class="form-group">
            <label>Devise</label>
            <select class="form-control" [(ngModel)]="form.devise">
              @for (d of devises; track d.code) { <option [value]="d.code">{{ d.libelle }}</option> }
            </select>
          </div>
          @if (ohada()) {
            <div class="form-group">
              <label data-tooltip="Registre du Commerce et du Crédit Mobilier. Apparaît sur vos documents officiels.">RCCM</label>
              <input class="form-control" [(ngModel)]="form.rccm" maxlength="50" placeholder="CI-ABJ-2024-B-12345" />
            </div>
            <div class="form-group">
              <label data-tooltip="Numéro de compte contribuable (identifiant fiscal). Requis pour la facturation.">Compte contribuable</label>
              <input class="form-control" [(ngModel)]="form.numero_contribuable" maxlength="30" placeholder="1234567 A" />
            </div>
          } @else {
            <div class="form-group">
              <label data-tooltip="Numéro d'identification à 14 chiffres. Apparaît sur vos documents officiels.">SIRET</label>
              <input class="form-control" [(ngModel)]="form.siret" maxlength="14" />
            </div>
            <div class="form-group">
              <label data-tooltip="Numéro d'identification fiscal. Requis pour les facturations.">TVA intracommunautaire</label>
              <input class="form-control" [(ngModel)]="form.tva_intracom" />
            </div>
          }
        </div>
        @if (identifiantsManquants().length) {
          <p class="hint-warning">À compléter avant d'émettre des factures légales : {{ identifiantsManquants().join(', ') }}. L'enregistrement n'est pas bloqué.</p>
        }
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
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .divider { border: none; border-top: 1px solid var(--border-light); margin: 1.25rem 0; }
    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.35rem; }
    .form-group.full { grid-column: 1 / -1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; }
    .form-control { border: 1px solid var(--border-color); border-radius: 4px; padding: 0.5rem 0.65rem; width: 100%; box-sizing: border-box; font-family: inherit; }
    .actions { margin-top: 1.25rem; display: flex; justify-content: flex-end; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-weight: 500; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .hint-warning { margin: 0.75rem 0 0; padding: 0.6rem 0.8rem; background: #fef3c7; color: #92400e; border-radius: 4px; font-size: 0.85rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger); color: var(--danger); border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--success-bg); border-left: 4px solid var(--success); color: var(--success); border-radius: 4px; }
    .empty { color: var(--text-secondary); text-align: center; padding: 1rem; }
    @media (max-width: 640px) { .form-grid { grid-template-columns: 1fr; } }
  `],
})
export class ParametresSocietePage implements OnInit {
  private adminApi = inject(AdminApiService);
  private deviseSvc = inject(DeviseService);

  readonly pays = [
    { code: 'CI', nom: "Côte d'Ivoire", devise: 'XOF' },
    { code: 'SN', nom: 'Sénégal', devise: 'XOF' },
    { code: 'BF', nom: 'Burkina Faso', devise: 'XOF' },
    { code: 'ML', nom: 'Mali', devise: 'XOF' },
    { code: 'BJ', nom: 'Bénin', devise: 'XOF' },
    { code: 'TG', nom: 'Togo', devise: 'XOF' },
    { code: 'NE', nom: 'Niger', devise: 'XOF' },
    { code: 'CM', nom: 'Cameroun', devise: 'XAF' },
    { code: 'GA', nom: 'Gabon', devise: 'XAF' },
    { code: 'CG', nom: 'Congo', devise: 'XAF' },
    { code: 'FR', nom: 'France', devise: 'EUR' },
  ];
  readonly devises = [
    { code: 'XOF', libelle: 'Franc CFA BCEAO (F CFA)' },
    { code: 'XAF', libelle: 'Franc CFA BEAC (F CFA)' },
    { code: 'EUR', libelle: 'Euro (€)' },
  ];
  readonly OHADA = ['CI', 'SN', 'BF', 'ML', 'BJ', 'TG', 'NE', 'CM', 'GA', 'CG'];

  ohada = () => this.OHADA.includes(this.form.pays ?? '');

  onPaysChange(code: string): void {
    this.form.pays = code;
    const p = this.pays.find(x => x.code === code);
    if (p) this.form.devise = p.devise;
  }

  loading = signal(true);
  saving = signal(false);
  error = signal('');
  success = signal('');
  form: ParametresSocieteUpdate = this.emptyForm();

  initialHasLogo = false;
  initialHasLogoIcon = false;
  initialHasFavicon = false;

  ngOnInit(): void {
    this.adminApi.getParametresSociete().subscribe({
      next: (p) => {
        this.form = {
          nom: p.nom,
          adresse: p.adresse,
          siret: p.siret ?? '',
          tva_intracom: p.tva_intracom ?? '',
          rccm: p.rccm ?? '',
          numero_contribuable: p.numero_contribuable ?? '',
          pays: p.pays ?? this.deviseSvc.pays(),
          devise: p.devise ?? this.deviseSvc.devise(),
          logo_url: p.logo_url ?? null,
        };
        this.initialHasLogo = !!p.logo_url;
        this.initialHasLogoIcon = !!p.logo_icon_url;
        this.initialHasFavicon = !!p.favicon_url;
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les paramètres.'));
        this.loading.set(false);
      },
    });
  }

  /** Seuls le nom et l'adresse sont indispensables pour enregistrer ; les identifiants légaux sont signalés mais ne bloquent pas. */
  isValid(): boolean {
    return !!(this.form.nom?.trim() && this.form.adresse?.trim());
  }

  identifiantsManquants(): string[] {
    const champs: [string | null | undefined, string][] = this.ohada()
      ? [[this.form.rccm, 'RCCM'], [this.form.numero_contribuable, 'compte contribuable']]
      : [[this.form.siret, 'SIRET'], [this.form.tva_intracom, 'TVA intracommunautaire']];
    return champs.filter(([v]) => !v?.trim()).map(([, nom]) => nom);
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
        this.deviseSvc.load();
        this.saving.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, "Erreur lors de l'enregistrement."));
        this.saving.set(false);
      },
    });
  }

  private emptyForm(): ParametresSocieteUpdate {
    return { nom: '', adresse: '', siret: '', tva_intracom: '', rccm: '', numero_contribuable: '', pays: 'CI', devise: 'XOF', logo_url: null };
  }
}
