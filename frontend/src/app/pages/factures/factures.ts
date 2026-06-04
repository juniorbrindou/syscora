import { Component, OnInit, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe, NgClass } from '@angular/common';
import { ApiService } from '../../services/api.service';
import { Facture } from '../../models';

@Component({
  selector: 'app-factures',
  standalone: true,
  imports: [DatePipe, DecimalPipe, NgClass],
  template: `
    <div class="page-header">
      <h1>Facturation</h1>
    </div>

    <div class="filters-bar">
      <select class="form-control" (change)="onTypeFilter($event)">
        <option value="">Toutes (ventes & achats)</option>
        <option value="VENTE">Ventes</option>
        <option value="ACHAT">Achats</option>
      </select>
      <select class="form-control" (change)="onStatutFilter($event)">
        <option value="">Tous les statuts</option>
        <option value="BROUILLON">Brouillon</option>
        <option value="EMISE">Émises</option>
        <option value="PAYEE">Payées</option>
        <option value="ANNULEE">Annulées</option>
      </select>
    </div>

    <div class="card">
      <table class="table">
        <thead>
          <tr>
            <th>Numéro</th><th>Type</th><th>Tiers</th><th>Date</th>
            <th class="text-right">HT</th><th class="text-right">TVA</th><th class="text-right">TTC</th>
            <th>Statut</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          @for (f of factures(); track f.id) {
            <tr>
              <td class="mono">{{ f.numero }}</td>
              <td><span class="badge" [class.badge--vente]="f.type==='VENTE'" [class.badge--achat]="f.type==='ACHAT'">{{ f.type }}</span></td>
              <td>{{ f.tiers?.raison_sociale || f.tiers_id }}</td>
              <td>{{ f.date_facture | date:'dd/MM/yyyy' }}</td>
              <td class="text-right">{{ f.total_ht | number:'1.2-2' }} €</td>
              <td class="text-right">{{ f.total_tva | number:'1.2-2' }} €</td>
              <td class="text-right"><strong>{{ f.total_ttc | number:'1.2-2' }} €</strong></td>
              <td><span class="badge" [ngClass]="statutBadge(f.statut)">{{ f.statut }}</span></td>
              <td class="actions">
                @if (f.statut === 'BROUILLON') {
                  <button class="btn btn-success btn-sm" (click)="emettre(f)">Émettre</button>
                }
              </td>
            </tr>
          }
        </tbody>
      </table>
      <div class="pagination">
        <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
        <span>{{ total() }} factures</span>
        <button class="btn btn-secondary" [disabled]="factures().length < limit" (click)="nextPage()">Suivant →</button>
      </div>
    </div>
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .filters-bar { display: flex; gap: 0.75rem; margin-bottom: 1rem; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid #d1d5db; border-radius: 6px; font-size: 0.875rem; }
    .card { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.75rem; text-align: left; border-bottom: 1px solid #f3f4f6; }
    .table th { font-weight: 600; color: #6b7280; font-size: 0.75rem; text-transform: uppercase; }
    .text-right { text-align: right; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500; }
    .badge--vente { background: #dbeafe; color: #1e40af; }
    .badge--achat { background: #fef3c7; color: #92400e; }
    .badge--brouillon { background: #f3f4f6; color: #6b7280; }
    .badge--emise { background: #dbeafe; color: #1e40af; }
    .badge--payee { background: #d1fae5; color: #065f46; }
    .badge--annulee { background: #fee2e2; color: #991b1b; }
    .actions { white-space: nowrap; }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn-success { background: #22c55e; color: white; }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  `],
})
export class FacturesPage implements OnInit {
  private api = inject(ApiService);

  factures = signal<Facture[]>([]);
  total = signal(0);
  skip = signal(0);
  typeFilter = signal('');
  statutFilter = signal('');
  readonly limit = 20;

  ngOnInit(): void { this.load(); }

  load(): void {
    this.api.getFactures(this.skip(), this.limit, this.typeFilter() || undefined, this.statutFilter() || undefined)
      .subscribe(r => { this.factures.set(r.data); this.total.set(r.meta.total); });
  }

  onTypeFilter(e: Event): void { this.typeFilter.set((e.target as HTMLSelectElement).value); this.skip.set(0); this.load(); }
  onStatutFilter(e: Event): void { this.statutFilter.set((e.target as HTMLSelectElement).value); this.skip.set(0); this.load(); }
  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }

  emettre(f: Facture): void {
    this.api.emettreFacture(f.id).subscribe(() => this.load());
  }

  statutBadge(statut: string): string {
    const map: Record<string, string> = {
      BROUILLON: 'badge--brouillon', EMISE: 'badge--emise', PAYEE: 'badge--payee', ANNULEE: 'badge--annulee',
    };
    return map[statut] ?? '';
  }
}
