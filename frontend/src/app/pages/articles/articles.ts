import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { DecimalPipe, NgClass } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { Article, TauxTVA, TypeArticle } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-articles',
  standalone: true,
  imports: [ReactiveFormsModule, NgClass, DecimalPipe],
  template: `
    <div class="page-header">
      <h1>Catalogue articles</h1>
      <button class="btn btn-primary" (click)="toggleForm()">
        {{ showForm() ? 'Annuler' : '+ Nouvel article' }}
      </button>
    </div>

    @if (success()) { <div class="alert alert-success">{{ success() }}</div> }

    @if (showForm()) {
      <div class="card mb-4">
        <h2 class="card-title">{{ editing() ? 'Modifier l\\'article' : 'Créer un article' }}</h2>
        <form [formGroup]="form" (ngSubmit)="submit()">
          <div class="form-row">
            <div class="form-group">
              <label>Code</label>
              <input type="text" formControlName="code" class="form-control" placeholder="SRV-CONSEIL" [readOnly]="!!editing()" />
            </div>
            <div class="form-group">
              <label>Type</label>
              <select formControlName="type" class="form-control">
                <option value="SERVICE">Service</option>
                <option value="PRODUIT">Produit</option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label>Désignation</label>
            <input type="text" formControlName="designation" class="form-control" />
          </div>
          <div class="form-group">
            <label>Description</label>
            <textarea formControlName="description" class="form-control" rows="2"></textarea>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Prix unitaire HT</label>
              <input type="number" formControlName="prix_unitaire_ht" class="form-control" min="0" step="0.01" />
            </div>
            <div class="form-group">
              <label>Taux TVA</label>
              <select formControlName="taux_tva_id" class="form-control">
                @for (t of tauxTVA(); track t.id) {
                  <option [value]="t.id">{{ t.libelle }}</option>
                }
              </select>
            </div>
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
        <option value="SERVICE">Services</option>
        <option value="PRODUIT">Produits</option>
      </select>
      <input type="text" class="form-control" placeholder="Rechercher code ou désignation…" (input)="onSearch($event)" />
    </div>

    <div class="card">
      <table class="table">
        <thead>
          <tr><th>Code</th><th>Désignation</th><th>Type</th><th>Prix HT</th><th>TVA</th><th>Statut</th><th></th></tr>
        </thead>
        <tbody>
          @for (a of articles(); track a.id) {
            <tr>
              <td class="mono">{{ a.code }}</td>
              <td>{{ a.designation }}</td>
              <td><span class="badge" [ngClass]="a.type === 'SERVICE' ? 'badge--service' : 'badge--produit'">{{ a.type === 'SERVICE' ? 'Service' : 'Produit' }}</span></td>
              <td class="mono">{{ a.prix_unitaire_ht | number:'1.2-2' }} €</td>
              <td>{{ tvaLabel(a.taux_tva_id) }}</td>
              <td><span class="badge" [class.badge--success]="a.is_active" [class.badge--neutral]="!a.is_active">{{ a.is_active ? 'Actif' : 'Inactif' }}</span></td>
              <td class="actions">
                <button class="btn btn-secondary btn-sm" (click)="edit(a)" title="Modifier">✏️</button>
                <button class="btn btn-danger btn-sm" (click)="remove(a)" title="Supprimer">🗑️</button>
              </td>
            </tr>
          } @empty {
            <tr><td colspan="7" class="empty">Aucun article</td></tr>
          }
        </tbody>
      </table>
      <div class="pagination">
        <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
        <span>{{ total() }} article(s)</span>
        <button class="btn btn-secondary" [disabled]="articles().length < limit" (click)="nextPage()">Suivant →</button>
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
    .empty { text-align: center; color: #9ca3af; padding: 2rem; }
    .actions { display: flex; gap: 0.25rem; }
    .badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500; }
    .badge--success { background: #d1fae5; color: #065f46; }
    .badge--service { background: #F2E8D0; color: #7A5A2A; }
    .badge--produit { background: #F2E8D0; color: #7A5A2A; }
    .badge--neutral { background: #f3f4f6; color: #6b7280; }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-primary { background: #A67C3C; color: white; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn-danger { background: #fee2e2; color: #991b1b; }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert { padding: 0.75rem; border-radius: 6px; margin-bottom: 1rem; }
    .alert-danger { background: #fee2e2; color: #991b1b; }
    .alert-success { background: #d1fae5; color: #065f46; }
    .mb-4 { margin-bottom: 1.5rem; }

    @media (max-width: 760px) {
      .page-header { align-items: stretch; flex-direction: column; }
      .page-header .btn { width: 100%; }
      .card { padding: 1rem; overflow-x: auto; -webkit-overflow-scrolling: touch; }
      .form-row { grid-template-columns: 1fr; }
      .filters-bar, .filters-bar .form-control { width: 100%; }
      .table { min-width: 720px; }
      .pagination { flex-wrap: wrap; }
      .pagination .btn { flex: 1 1 140px; }
    }
  `],
})
export class ArticlesPage implements OnInit {
  private facturationApi = inject(FacturationApiService);
  private comptaApi = inject(ComptaApiService);
  private fb = inject(FormBuilder);
  private destroyRef = inject(DestroyRef);

  articles = signal<Article[]>([]);
  tauxTVA = signal<TauxTVA[]>([]);
  total = signal(0);
  showForm = signal(false);
  submitting = signal(false);
  error = signal('');
  success = signal('');
  editing = signal<Article | null>(null);
  skip = signal(0);
  typeFilter = signal('');
  searchQuery = signal('');
  readonly limit = 20;

  form = this.fb.group({
    code: ['', Validators.required],
    designation: ['', Validators.required],
    description: [''],
    type: ['SERVICE' as TypeArticle, Validators.required],
    prix_unitaire_ht: [0, [Validators.required, Validators.min(0)]],
    taux_tva_id: [null as number | null, Validators.required],
  });

  ngOnInit(): void {
    this.comptaApi.getTauxTVA()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(taux => this.tauxTVA.set(taux));
    this.load();
  }

  load(): void {
    this.facturationApi.getArticles({
      skip: this.skip(),
      limit: this.limit,
      type: this.typeFilter() || undefined,
      search: this.searchQuery() || undefined,
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(r => { this.articles.set(r.data); this.total.set(r.meta.total); });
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

  tvaLabel(id: number): string {
    return this.tauxTVA().find(t => t.id === id)?.libelle ?? '—';
  }

  toggleForm(): void {
    this.showForm.update(v => !v);
    if (!this.showForm()) {
      this.form.reset({ type: 'SERVICE', prix_unitaire_ht: 0, taux_tva_id: null });
      this.editing.set(null);
      this.error.set('');
    }
  }

  edit(a: Article): void {
    this.editing.set(a);
    this.form.patchValue({
      code: a.code,
      designation: a.designation,
      description: a.description ?? '',
      type: a.type,
      prix_unitaire_ht: a.prix_unitaire_ht,
      taux_tva_id: a.taux_tva_id,
    });
    this.showForm.set(true);
  }

  remove(a: Article): void {
    if (!confirm(`Supprimer l'article ${a.code} ?`)) return;
    this.facturationApi.deleteArticle(a.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: message => { this.success.set(message ?? 'Article supprimé'); this.load(); },
        error: err => this.error.set(getApiErrorMessage(err, 'Suppression impossible.')),
      });
  }

  submit(): void {
    if (this.form.invalid) return;
    this.submitting.set(true);
    this.error.set('');
    this.success.set('');
    const v = this.form.value;
    const payload = {
      code: v.code!,
      designation: v.designation!,
      description: v.description || undefined,
      type: v.type!,
      prix_unitaire_ht: Number(v.prix_unitaire_ht),
      taux_tva_id: Number(v.taux_tva_id),
    };

    const request$ = this.editing()
      ? this.facturationApi.updateArticle(this.editing()!.id, payload)
      : this.facturationApi.createArticle(payload);

    request$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.success.set(this.editing() ? 'Article mis à jour' : 'Article créé');
        this.toggleForm(); this.load(); this.submitting.set(false);
      },
      error: err => {
        this.error.set(getApiErrorMessage(err, 'Enregistrement impossible.'));
        this.submitting.set(false);
      },
    });
  }
}
