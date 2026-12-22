import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { forkJoin } from 'rxjs';
import { DatePipe, NgClass } from '@angular/common';
import { RouterLink } from '@angular/router';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { Article, Devis, DevisStatut, TauxTVA, Tiers } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';
import { DevisFormComponent } from './components/devis-form/devis-form';
import { PiecesJointesModalComponent } from '../../shared/pieces-jointes/pieces-jointes-modal';

const STATUTS: { value: DevisStatut | ''; label: string }[] = [
  { value: '', label: 'Tous' },
  { value: 'BROUILLON', label: 'Brouillons' },
  { value: 'ENVOYE', label: 'Envoyés' },
  { value: 'ACCEPTE', label: 'Acceptés' },
  { value: 'REFUSE', label: 'Refusés' },
  { value: 'EXPIRE', label: 'Expirés' },
  { value: 'CONVERTI', label: 'Convertis' },
];

@Component({
  selector: 'app-devis',
  standalone: true,
  imports: [MontantPipe, DatePipe, NgClass, RouterLink, DevisFormComponent, PiecesJointesModalComponent],
  template: `
    <div class="page-header">
      <div>
        <h1>Devis</h1>
        <p class="subtitle">Propositions commerciales — du brouillon à la facture</p>
      </div>
      <button class="btn btn-primary" (click)="openForm(null)">+ Nouveau devis</button>
    </div>

    @if (pageMessage()) { <div class="alert alert-success">{{ pageMessage() }}</div> }
    @if (pageError()) { <div class="alert alert-danger">{{ pageError() }}</div> }

    <div class="filters-bar">
      <div class="filter-badges">
        @for (s of statuts; track s.value) {
          <button type="button" class="badge badge--filter"
                  [class.badge--filter-active]="statutFilter() === s.value"
                  (click)="setStatutFilter(s.value)">{{ s.label }}</button>
        }
      </div>
      <input type="text" class="form-control search" placeholder="N° de devis…" (input)="onSearch($event)" />
    </div>

    <div class="card">
      <table class="data-table">
        <thead>
          <tr><th>Numéro</th><th>Client</th><th>Date</th><th>Validité</th><th class="text-right">Total TTC</th><th>Statut</th><th></th></tr>
        </thead>
        <tbody>
          @for (d of devisList(); track d.id) {
            <tr>
              <td class="mono">{{ d.numero }}</td>
              <td>{{ d.tiers?.raison_sociale ?? d.tiers_id }}</td>
              <td>{{ d.date_devis | date:'dd/MM/yyyy' }}</td>
              <td>{{ d.date_validite | date:'dd/MM/yyyy' }}</td>
              <td class="text-right mono">{{ d.total_ttc | montant }}</td>
              <td><span class="badge" [ngClass]="statutBadge(d.statut)">{{ statutLabel(d.statut) }}</span></td>
              <td class="actions">
                @if (d.statut === 'BROUILLON') {
                  <button class="btn btn-secondary btn-sm" (click)="openForm(d)" title="Modifier">Modifier</button>
                  <button class="btn btn-primary btn-sm" (click)="envoyer(d)">Envoyer</button>
                  <button class="btn btn-danger btn-sm" (click)="remove(d)" title="Supprimer">Supprimer</button>
                }
                @if (d.statut === 'ENVOYE') {
                  <button class="btn btn-success btn-sm" (click)="accepter(d)">Accepter</button>
                  <button class="btn btn-danger btn-sm" (click)="refuser(d)">Refuser</button>
                }
                @if (d.statut === 'ACCEPTE') {
                  <button class="btn btn-primary btn-sm" (click)="convertir(d)">→ Facture</button>
                }
                @if (d.statut === 'CONVERTI' && d.facture_id) {
                  <a class="btn btn-secondary btn-sm" routerLink="/factures" title="Voir la facture">Facture ↗</a>
                }
                @if (d.statut !== 'BROUILLON') {
                  <button class="btn btn-secondary btn-sm" (click)="downloadPdf(d)" [disabled]="pdfLoadingId() === d.id" title="PDF">
                    {{ pdfLoadingId() === d.id ? '…' : 'PDF' }}
                  </button>
                }
                <button class="btn btn-secondary btn-sm" (click)="pjDevis.set(d)" title="Pièces jointes">Pièces</button>
              </td>
            </tr>
          } @empty {
            <tr><td colspan="7" class="empty-row">Aucun devis</td></tr>
          }
        </tbody>
      </table>
      <div class="pagination">
        <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
        <span>{{ total() }} devis</span>
        <button class="btn btn-secondary" [disabled]="devisList().length < limit" (click)="nextPage()">Suivant →</button>
      </div>
    </div>

    @if (showForm()) {
      <app-devis-form [tauxTVA]="tauxTVA()" [tiers]="tiers()" [articles]="articles()"
                      [devis]="editingDevis()"
                      (close)="showForm.set(false)"
                      (saved)="onSaved()" />
    }

    @if (pjDevis(); as d) {
      <app-pieces-jointes-modal entiteType="DEVIS" [entiteId]="d.id"
                                [titre]="d.numero"
                                (close)="pjDevis.set(null)" />
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .subtitle { margin: 0.25rem 0 0; font-size: 0.85rem; color: var(--text-secondary); }
    .filters-bar { display: flex; gap: 1rem; margin-bottom: 1rem; flex-wrap: wrap; align-items: center; }
    .filter-badges { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .badge { padding: 0.3rem 0.7rem; border-radius: 999px; font-size: 0.78rem; font-weight: 500; }
    .badge--filter { cursor: pointer; border: 2px solid transparent; background: var(--neutral-bg); color: var(--text-primary); opacity: 0.72; }
    .badge--filter-active { opacity: 1; font-weight: 600; box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 20%, transparent); }
    .badge--brouillon { background: var(--neutral-bg); color: var(--text-secondary); }
    .badge--envoye { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--accepte { background: var(--success-bg); color: var(--success); }
    .badge--refuse { background: var(--danger-bg); color: var(--danger); }
    .badge--expire { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--converti { background: var(--primary-bg); color: var(--primary-dark); }
    .search { max-width: 200px; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .text-right { text-align: right !important; }
    .actions { display: flex; gap: 0.3rem; flex-wrap: wrap; }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; text-decoration: none; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-success { background: var(--success-bg); color: var(--success); }
    .btn-danger { background: var(--danger-bg); color: var(--danger); }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px; font-size: 0.875rem; }
    .alert { padding: 0.75rem; border-radius: 4px; margin-bottom: 1rem; }
    .alert-danger { background: var(--danger-bg); color: var(--danger); }
    .alert-success { background: var(--success-bg); color: var(--success); }

    @media (max-width: 760px) {
      .page-header { align-items: stretch; flex-direction: column; }
      .page-header .btn { width: 100%; }
      .card { padding: 1rem; overflow-x: auto; -webkit-overflow-scrolling: touch; }
      .data-table { min-width: 860px; }
      .filters-bar .search { max-width: none; width: 100%; }
      .pagination { flex-wrap: wrap; }
    }
  `],
})
export class DevisPage implements OnInit {
  private facturationApi = inject(FacturationApiService);
  private comptaApi = inject(ComptaApiService);
  private destroyRef = inject(DestroyRef);

  devisList = signal<Devis[]>([]);
  total = signal(0);
  skip = signal(0);
  statutFilter = signal<DevisStatut | ''>('');
  searchQuery = signal('');
  pageMessage = signal('');
  pageError = signal('');
  pdfLoadingId = signal<number | null>(null);

  tiers = signal<Tiers[]>([]);
  tauxTVA = signal<TauxTVA[]>([]);
  articles = signal<Article[]>([]);

  showForm = signal(false);
  editingDevis = signal<Devis | null>(null);
  pjDevis = signal<Devis | null>(null);

  readonly limit = 20;
  readonly statuts = STATUTS;

  ngOnInit(): void {
    this.load();
    forkJoin({
      tiers: this.facturationApi.getTiers(0, 200, undefined, undefined, 'CLIENT'),
      tva: this.comptaApi.getTauxTVA(),
      articles: this.facturationApi.getArticles({ limit: 200, actif: true }),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(({ tiers, tva, articles }) => {
        this.tiers.set(tiers.data);
        this.tauxTVA.set(tva);
        this.articles.set(articles.data);
      });
  }

  load(): void {
    this.facturationApi.getDevisList({
      skip: this.skip(),
      limit: this.limit,
      statut: this.statutFilter() || undefined,
      search: this.searchQuery() || undefined,
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(r => { this.devisList.set(r.data); this.total.set(r.meta.total); });
  }

  setStatutFilter(value: DevisStatut | ''): void { this.statutFilter.set(value); this.skip.set(0); this.load(); }
  onSearch(e: Event): void { this.searchQuery.set((e.target as HTMLInputElement).value); this.skip.set(0); this.load(); }
  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }

  statutLabel(s: DevisStatut): string {
    return { BROUILLON: 'Brouillon', ENVOYE: 'Envoyé', ACCEPTE: 'Accepté', REFUSE: 'Refusé', EXPIRE: 'Expiré', CONVERTI: 'Converti' }[s];
  }

  statutBadge(s: DevisStatut): string {
    return {
      BROUILLON: 'badge--brouillon', ENVOYE: 'badge--envoye', ACCEPTE: 'badge--accepte',
      REFUSE: 'badge--refuse', EXPIRE: 'badge--expire', CONVERTI: 'badge--converti',
    }[s];
  }

  openForm(devis: Devis | null): void {
    this.editingDevis.set(devis);
    this.showForm.set(true);
    this.pageMessage.set('');
    this.pageError.set('');
  }

  onSaved(): void {
    this.pageMessage.set(this.editingDevis() ? 'Devis mis à jour.' : 'Devis créé.');
    this.editingDevis.set(null);
    this.load();
  }

  envoyer(d: Devis): void { this.transition(this.facturationApi.envoyerDevis(d.id), `Devis ${d.numero} envoyé.`); }
  accepter(d: Devis): void { this.transition(this.facturationApi.accepterDevis(d.id), `Devis ${d.numero} accepté.`); }
  refuser(d: Devis): void { this.transition(this.facturationApi.refuserDevis(d.id), `Devis ${d.numero} refusé.`); }

  private transition(req$: ReturnType<FacturationApiService['envoyerDevis']>, successMsg: string): void {
    this.pageError.set('');
    req$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => { this.pageMessage.set(successMsg); this.load(); },
      error: err => this.pageError.set(getApiErrorMessage(err, 'Action impossible.')),
    });
  }

  convertir(d: Devis): void {
    if (!confirm(`Convertir le devis ${d.numero} en facture ?`)) return;
    this.pageError.set('');
    this.facturationApi.convertirDevis(d.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: facture => { this.pageMessage.set(`Devis converti — facture ${facture.numero} créée en brouillon.`); this.load(); },
        error: err => this.pageError.set(getApiErrorMessage(err, 'Conversion impossible.')),
      });
  }

  remove(d: Devis): void {
    if (!confirm(`Supprimer le devis ${d.numero} ?`)) return;
    this.facturationApi.deleteDevis(d.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => { this.pageMessage.set('Devis supprimé.'); this.load(); },
        error: err => this.pageError.set(getApiErrorMessage(err, 'Suppression impossible.')),
      });
  }

  downloadPdf(d: Devis): void {
    this.pdfLoadingId.set(d.id);
    this.facturationApi.downloadDevisPdf(d.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: blob => {
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `${d.numero}.pdf`;
          a.click();
          URL.revokeObjectURL(url);
          this.pdfLoadingId.set(null);
        },
        error: err => {
          this.pageError.set(getApiErrorMessage(err, 'Téléchargement impossible.'));
          this.pdfLoadingId.set(null);
        },
      });
  }
}
