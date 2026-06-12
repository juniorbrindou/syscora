import { Component, OnInit, inject, signal } from '@angular/core';
import { NgClass } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { Tiers, TypeTiers } from '../../models';

@Component({
  selector: 'app-tiers',
  standalone: true,
  imports: [ReactiveFormsModule, NgClass],
  template: `
    <div class="page-header">
      <h1>Tiers — Clients & Fournisseurs</h1>
      <button class="btn btn-primary" (click)="toggleForm()">
        {{ showForm() ? 'Annuler' : '+ Nouveau tiers' }}
      </button>
    </div>

    @if (showForm()) {
      <div class="card mb-4">
        <h2 class="card-title">{{ editing() ? 'Modifier le tiers' : 'Créer un tiers' }}</h2>
        <form [formGroup]="form" (ngSubmit)="submit()">
          <div class="form-row">
            <div class="form-group">
              <label>Code</label>
              <input type="text" formControlName="code" class="form-control" placeholder="CLI-001" [readOnly]="!!editing()" />
            </div>
            <div class="form-group">
              <label>Type</label>
              <select formControlName="type" class="form-control">
                <option value="CLIENT">Client</option>
                <option value="FOURNISSEUR">Fournisseur</option>
                <option value="LES_DEUX">Client & Fournisseur</option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label>Raison sociale</label>
            <input type="text" formControlName="raison_sociale" class="form-control" />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Email</label>
              <input type="email" formControlName="email" class="form-control" />
            </div>
            <div class="form-group">
              <label>Téléphone</label>
              <input type="text" formControlName="telephone" class="form-control" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>SIRET (14 chiffres)</label>
              <input type="text" formControlName="siret" class="form-control" placeholder="12345678901234" maxlength="14" />
            </div>
            <div class="form-group">
              <label>N° TVA intracommunautaire</label>
              <input type="text" formControlName="tva_intracom" class="form-control" placeholder="FR32123456789" maxlength="20" />
            </div>
          </div>
          <div class="form-group">
            <label>Pays (code ISO)</label>
            <input type="text" formControlName="code_pays" class="form-control" placeholder="FR" maxlength="2" style="text-transform:uppercase; max-width: 100px;" />
          </div>
          @if (error()) { <div class="alert alert-danger">{{ error() }}</div> }
          <button type="submit" class="btn btn-primary" [disabled]="form.invalid || submitting()">
            {{ submitting() ? 'Enregistrement…' : (editing() ? 'Mettre à jour' : 'Créer') }}
          </button>
        </form>
      </div>
    }

    <div class="filters-bar">
      <select class="form-control" (change)="onTypeFilter($event)">
        <option value="">Tous les types</option>
        <option value="CLIENT">Clients</option>
        <option value="FOURNISSEUR">Fournisseurs</option>
        <option value="LES_DEUX">Les deux</option>
      </select>
      <input type="text" class="form-control" placeholder="Rechercher…" (input)="onSearch($event)" />
    </div>

    <div class="card">
      <table class="table">
        <thead>
          <tr><th>Code</th><th>Raison sociale</th><th>Type</th><th>Email</th><th>SIRET</th><th>Statut</th><th></th></tr>
        </thead>
        <tbody>
          @for (t of tiers(); track t.id) {
            <tr>
              <td class="mono">{{ t.code }}</td>
              <td>{{ t.raison_sociale }}</td>
              <td><span class="badge" [ngClass]="typeBadge(t.type)">{{ typeLabel(t.type) }}</span></td>
              <td>{{ t.email || '—' }}</td>
              <td class="mono">{{ t.siret || '—' }}</td>
              <td><span class="badge" [class.badge--success]="t.is_active" [class.badge--neutral]="!t.is_active">{{ t.is_active ? 'Actif' : 'Inactif' }}</span></td>
              <td>
                <button class="btn btn-secondary btn-sm" (click)="edit(t)">✏️</button>
              </td>
            </tr>
          }
        </tbody>
      </table>
      <div class="pagination">
        <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
        <span>{{ total() }} tiers</span>
        <button class="btn btn-secondary" [disabled]="tiers().length < limit" (click)="nextPage()">Suivant →</button>
      </div>
    </div>
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); min-width: 0; }
    .card-title { font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-group { margin-bottom: 1rem; }
    .form-group label { display: block; font-size: 0.875rem; font-weight: 500; margin-bottom: 0.25rem; }
    .form-control { width: 100%; padding: 0.5rem 0.75rem; border: 1px solid #d1d5db; border-radius: 6px; font-size: 0.875rem; }
    .filters-bar { display: flex; gap: 0.75rem; margin-bottom: 1rem; flex-wrap: wrap; }
    .filters-bar .form-control { min-width: 180px; flex: 1; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.75rem; text-align: left; border-bottom: 1px solid #f3f4f6; }
    .table th { font-weight: 600; color: #6b7280; font-size: 0.75rem; text-transform: uppercase; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500; }
    .badge--success { background: #d1fae5; color: #065f46; }
    .badge--client { background: #dbeafe; color: #1e40af; }
    .badge--fournisseur { background: #fef3c7; color: #92400e; }
    .badge--lesdeux { background: #ede9fe; color: #5b21b6; }
    .badge--neutral { background: #f3f4f6; color: #6b7280; }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-primary { background: #3b82f6; color: white; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert { padding: 0.75rem; border-radius: 6px; margin-bottom: 1rem; }
    .alert-danger { background: #fee2e2; color: #991b1b; }
    .mb-4 { margin-bottom: 1.5rem; }

    @media (max-width: 760px) {
      .page-header {
        align-items: stretch;
        flex-direction: column;
      }

      .page-header .btn {
        width: 100%;
      }

      .card {
        padding: 1rem;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }

      .form-row {
        grid-template-columns: 1fr;
      }

      .filters-bar,
      .filters-bar .form-control {
        width: 100%;
      }

      .table {
        min-width: 760px;
      }

      .pagination {
        flex-wrap: wrap;
      }

      .pagination .btn {
        flex: 1 1 140px;
      }
    }
  `],
})
export class TiersPage implements OnInit {
  private facturationApi = inject(FacturationApiService);
  private fb = inject(FormBuilder);

  tiers = signal<Tiers[]>([]);
  total = signal(0);
  showForm = signal(false);
  submitting = signal(false);
  error = signal('');
  editing = signal<Tiers | null>(null);
  skip = signal(0);
  typeFilter = signal('');
  searchQuery = signal('');
  readonly limit = 20;

  form = this.fb.group({
    code: ['', Validators.required],
    raison_sociale: ['', Validators.required],
    type: ['CLIENT' as TypeTiers, Validators.required],
    email: [''],
    telephone: [''],
    siret: [''],
    tva_intracom: [''],
    code_pays: ['FR'],
  });

  ngOnInit(): void { this.load(); }

  load(): void {
    this.facturationApi.getTiers(this.skip(), this.limit, this.typeFilter() || undefined, this.searchQuery() || undefined)
      .subscribe(r => { this.tiers.set(r.data); this.total.set(r.meta.total); });
  }

  onTypeFilter(e: Event): void {
    this.typeFilter.set((e.target as HTMLSelectElement).value);
    this.skip.set(0); this.load();
  }

  onSearch(e: Event): void {
    this.searchQuery.set((e.target as HTMLInputElement).value);
    this.skip.set(0); this.load();
  }

  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }

  toggleForm(): void {
    this.showForm.update(v => !v);
    if (!this.showForm()) { this.form.reset({ type: 'CLIENT' }); this.editing.set(null); this.error.set(''); }
  }

  edit(t: Tiers): void {
    this.editing.set(t);
    this.form.patchValue({
      code: t.code, raison_sociale: t.raison_sociale, type: t.type,
      email: t.email ?? '', telephone: t.telephone ?? '', siret: t.siret ?? '',
      tva_intracom: t.tva_intracom ?? '', code_pays: t.code_pays ?? 'FR',
    });
    this.showForm.set(true);
  }

  typeLabel(type: TypeTiers): string { return { CLIENT: 'Client', FOURNISSEUR: 'Fournisseur', LES_DEUX: 'Les deux' }[type]; }
  typeBadge(type: TypeTiers): string { return { CLIENT: 'badge--client', FOURNISSEUR: 'badge--fournisseur', LES_DEUX: 'badge--lesdeux' }[type]; }

  submit(): void {
    if (this.form.invalid) return;
    this.submitting.set(true);
    this.error.set('');
    const v = this.form.value as any;
    const payload = {
      ...v,
      siret: v.siret?.replace(/\s/g, '') || undefined,
      tva_intracom: v.tva_intracom?.replace(/\s/g, '') || undefined,
      code_pays: v.code_pays?.toUpperCase() || 'FR',
    };

    if (this.editing()) {
      this.facturationApi.updateTiers(this.editing()!.id, payload).subscribe({
        next: () => { this.toggleForm(); this.load(); this.submitting.set(false); },
        error: err => { this.error.set(err.error?.message ?? 'Erreur'); this.submitting.set(false); },
      });
    } else {
      this.facturationApi.createTiers(payload).subscribe({
        next: () => { this.toggleForm(); this.load(); this.submitting.set(false); },
        error: err => { this.error.set(err.error?.message ?? 'Erreur'); this.submitting.set(false); },
      });
    }
  }
}
