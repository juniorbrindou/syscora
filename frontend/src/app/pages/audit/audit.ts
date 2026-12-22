import { Component, OnInit, inject, signal } from '@angular/core';
import { DatePipe, NgClass } from '@angular/common';
import { AdminApiService } from '../../services/api/admin-api.service';
import { AuditLog } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

const RESOURCE_TYPES = [
  '', 'User', 'Facture', 'PeriodeComptable', 'Budget', 'EcritureGrandLivre',
  'Tiers', 'RapprochementBancaire', 'CompteBancaire', 'RevisionBudget', 'Rapport', 'PlanComptable',
];

@Component({
  selector: 'app-audit',
  standalone: true,
  imports: [DatePipe, NgClass],
  template: `
    <div class="page-header">
      <div>
        <h1>Journal d'audit</h1>
        <p class="subtitle">{{ total() }} entrée(s) · traçabilité des actions</p>
      </div>
    </div>

    <div class="filters-bar">
      <select class="form-control" [value]="resourceFilter()" (change)="onResourceFilter($event)">
        <option value="">Tous les types de ressource</option>
        @for (t of resourceTypes; track t) {
          @if (t) { <option [value]="t">{{ t }}</option> }
        }
      </select>
    </div>

    @if (error()) {
      <div class="alert-error" role="alert">{{ error() }}</div>
    }

    <div class="card">
      @if (loading()) {
        <p class="empty-state">Chargement…</p>
      } @else if (logs().length === 0) {
        <div class="empty-state">Aucune entrée d'audit.</div>
      } @else {
        <table class="data-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Utilisateur</th>
              <th>Action</th>
              <th>Ressource</th>
              <th>ID</th>
              <th>Détails</th>
              <th>IP</th>
            </tr>
          </thead>
          <tbody>
            @for (log of logs(); track log.id) {
              <tr>
                <td class="nowrap">{{ log.created_at | date:'dd/MM/yyyy HH:mm:ss' }}</td>
                <td>{{ log.user_email || '—' }}</td>
                <td><span class="badge" [ngClass]="actionBadge(log.action)">{{ log.action }}</span></td>
                <td>{{ log.resource_type }}</td>
                <td class="mono">{{ log.resource_id || '—' }}</td>
                <td class="details">{{ log.details || '—' }}</td>
                <td class="mono">{{ log.ip_address || '—' }}</td>
              </tr>
            }
          </tbody>
        </table>
        <div class="pagination">
          <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
          <span>{{ skip() + 1 }}–{{ skip() + logs().length }} / {{ total() }}</span>
          <button class="btn btn-secondary" [disabled]="skip() + logs().length >= total()" (click)="nextPage()">Suivant →</button>
        </div>
      }
    </div>
  `,
  styles: [`
    .page-header { margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .subtitle { margin: 0.25rem 0 0; font-size: 0.85rem; color: var(--text-secondary); }
    .filters-bar { margin-bottom: 1rem; max-width: 320px; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px; font-size: 0.875rem; width: 100%; box-sizing: border-box; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); overflow-x: auto; }
    .table tbody tr:hover { background: var(--bg-hover); }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .nowrap { white-space: nowrap; }
    .details { max-width: 280px; word-break: break-word; }
    .empty-state { text-align: center; padding: 2rem; color: var(--text-secondary); }
    .badge { padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--create { background: var(--success-bg); color: var(--success); }
    .badge--update { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--delete { background: var(--danger-bg); color: var(--danger); }
    .badge--login { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--logout { background: var(--neutral-bg); color: var(--text-primary); }
    .badge--export { background: var(--primary-bg); color: var(--primary-dark); }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger); border-radius: 4px; color: var(--danger); font-size: 0.875rem; }
  `],
})
export class AuditPage implements OnInit {
  private adminApi = inject(AdminApiService);

  logs = signal<AuditLog[]>([]);
  total = signal(0);
  skip = signal(0);
  resourceFilter = signal('');
  loading = signal(false);
  error = signal('');
  readonly limit = 50;
  readonly resourceTypes = RESOURCE_TYPES;

  ngOnInit(): void { this.load(); }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.adminApi.getAuditLogs(this.skip(), this.limit, this.resourceFilter() || undefined).subscribe({
      next: (r: any) => {
        this.logs.set(r.data);
        this.total.set(r.meta.total);
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger le journal d\'audit.'));
        this.loading.set(false);
      },
    });
  }

  onResourceFilter(e: Event): void {
    this.resourceFilter.set((e.target as HTMLSelectElement).value);
    this.skip.set(0);
    this.load();
  }

  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }

  actionBadge(action: string): string {
    const map: Record<string, string> = {
      CREATE: 'badge--create', UPDATE: 'badge--update', DELETE: 'badge--delete',
      LOGIN: 'badge--login', LOGOUT: 'badge--logout', EXPORT: 'badge--export',
    };
    return map[action] ?? '';
  }
}
