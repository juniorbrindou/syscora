import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { ParametresSociete, ParametresSocieteUpdate } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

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
            <label>SIRET *</label>
            <input class="form-control" [(ngModel)]="form.siret" maxlength="14" />
          </div>
          <div class="form-group">
            <label>TVA intracommunautaire *</label>
            <input class="form-control" [(ngModel)]="form.tva_intracom" />
          </div>
          <div class="form-group full">
            <label>Logo URL (optionnel)</label>
            <input class="form-control" [(ngModel)]="form.logo_url" placeholder="https://…" />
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
    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.35rem; }
    .form-group.full { grid-column: 1 / -1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; }
    .form-control { border: 1px solid #d1d5db; border-radius: 6px; padding: 0.5rem 0.65rem; width: 100%; box-sizing: border-box; font-family: inherit; }
    .actions { margin-top: 1.25rem; display: flex; justify-content: flex-end; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-weight: 500; }
    .btn-primary { background: #6366f1; color: white; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #fee2e2; border-left: 4px solid #ef4444; color: #991b1b; border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #d1fae5; border-left: 4px solid #22c55e; color: #065f46; border-radius: 4px; }
    .empty { color: #6b7280; text-align: center; padding: 1rem; }
    @media (max-width: 640px) { .form-grid { grid-template-columns: 1fr; } }
  `],
})
export class ParametresSocietePage implements OnInit {
  private api = inject(ApiService);

  loading = signal(true);
  saving = signal(false);
  error = signal('');
  success = signal('');
  form: ParametresSocieteUpdate = this.emptyForm();

  ngOnInit(): void {
    this.api.getParametresSociete().subscribe({
      next: (p) => {
        this.form = {
          nom: p.nom,
          adresse: p.adresse,
          siret: p.siret,
          tva_intracom: p.tva_intracom,
          logo_url: p.logo_url ?? '',
        };
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les paramètres.'));
        this.loading.set(false);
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
    const payload: ParametresSocieteUpdate = {
      ...this.form,
      logo_url: this.form.logo_url?.trim() || null,
    };
    this.api.updateParametresSociete(payload).subscribe({
      next: () => {
        this.success.set('Paramètres enregistrés avec succès.');
        this.saving.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Erreur lors de l\'enregistrement.'));
        this.saving.set(false);
      },
    });
  }

  private emptyForm(): ParametresSocieteUpdate {
    return { nom: '', adresse: '', siret: '', tva_intracom: '', logo_url: '' };
  }
}
