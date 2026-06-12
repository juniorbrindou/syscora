import { Component, OnInit, inject, signal } from '@angular/core';
import { NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { AxeAnalytique, SectionAnalytique } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-sections',
  standalone: true,
  imports: [FormsModule, NgClass],
  template: `
    <div class="page-header">
      <div>
        <h1>Sections analytiques</h1>
        <p class="subtitle">Ventilation fine par axe analytique</p>
      </div>
      <button class="btn btn-primary" (click)="openForm()">+ Nouvelle section</button>
    </div>

    @if (error()) { <div class="alert-error">{{ error() }}</div> }

    <div class="card filters">
      <label>Filtrer par axe</label>
      <select class="form-control" [(ngModel)]="axeFilter" (ngModelChange)="load()">
        <option [ngValue]="null">Tous les axes</option>
        @for (a of axes(); track a.id) {
          <option [ngValue]="a.id">{{ a.code }} — {{ a.libelle }}</option>
        }
      </select>
    </div>

    <div class="card">
      @if (loading()) {
        <p class="empty">Chargement…</p>
      } @else if (sections().length === 0) {
        <p class="empty">Aucune section.</p>
      } @else {
        <table class="table">
          <thead>
            <tr><th>Code</th><th>Libellé</th><th>Axe</th><th>Statut</th><th></th></tr>
          </thead>
          <tbody>
            @for (s of sections(); track s.id) {
              <tr>
                <td class="mono">{{ s.code }}</td>
                <td>{{ s.libelle }}</td>
                <td>{{ axeLabel(s.axe_id) }}</td>
                <td><span class="badge" [ngClass]="s.is_active ? 'badge--ok' : 'badge--off'">{{ s.is_active ? 'Actif' : 'Inactif' }}</span></td>
                <td class="actions">
                  <button class="btn btn-secondary btn-sm" (click)="edit(s)">Modifier</button>
                  <button class="btn btn-secondary btn-sm" (click)="remove(s)">Supprimer</button>
                </td>
              </tr>
            }
          </tbody>
        </table>
      }
    </div>

    @if (showForm()) {
      <div class="modal-backdrop" (click)="closeForm()"></div>
      <div class="modal">
        <h2>{{ editId() ? 'Modifier' : 'Nouvelle' }} section</h2>
        <div class="form-group">
          <label>Code *</label>
          <input class="form-control" [(ngModel)]="form.code" />
        </div>
        <div class="form-group">
          <label>Libellé *</label>
          <input class="form-control" [(ngModel)]="form.libelle" />
        </div>
        <div class="form-group">
          <label>Axe *</label>
          <select class="form-control" [(ngModel)]="form.axe_id">
            @for (a of axes(); track a.id) {
              <option [ngValue]="a.id">{{ a.code }} — {{ a.libelle }}</option>
            }
          </select>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" (click)="closeForm()">Annuler</button>
          <button class="btn btn-primary" (click)="save()" [disabled]="saving()">Enregistrer</button>
        </div>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: #6b7280; font-size: 0.85rem; }
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); margin-bottom: 1rem; }
    .filters .form-control { max-width: 320px; margin-top: 0.35rem; }
    .form-control { border: 1px solid #d1d5db; border-radius: 6px; padding: 0.5rem 0.65rem; width: 100%; box-sizing: border-box; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.65rem; border-bottom: 1px solid #f3f4f6; text-align: left; }
    .mono { font-family: monospace; }
    .badge { padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--ok { background: #d1fae5; color: #065f46; }
    .badge--off { background: #f3f4f6; color: #6b7280; }
    .actions { display: flex; gap: 0.35rem; }
    .btn { padding: 0.45rem 0.9rem; border-radius: 6px; border: none; cursor: pointer; }
    .btn-sm { padding: 0.3rem 0.6rem; font-size: 0.78rem; }
    .btn-primary { background: #6366f1; color: white; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.4); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%,-50%); background: white; padding: 1.5rem; border-radius: 10px; z-index: 101; width: min(420px,94vw); display: flex; flex-direction: column; gap: 0.75rem; }
    .form-group label { display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 0.3rem; }
    .modal-actions { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 0.5rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #fee2e2; color: #991b1b; border-radius: 4px; }
    .empty { text-align: center; color: #6b7280; padding: 1.5rem; }
  `],
})
export class SectionsPage implements OnInit {
  private comptaApi = inject(ComptaApiService);

  sections = signal<SectionAnalytique[]>([]);
  axes = signal<AxeAnalytique[]>([]);
  loading = signal(false);
  saving = signal(false);
  showForm = signal(false);
  editId = signal<number | null>(null);
  error = signal('');
  axeFilter: number | null = null;
  form = { code: '', libelle: '', axe_id: 0 };

  ngOnInit(): void {
    this.comptaApi.getAxes().subscribe((a: any) => this.axes.set(a));
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.comptaApi.getSections(0, 200, this.axeFilter ?? undefined).subscribe({
      next: (r: any) => { this.sections.set(r.data); this.loading.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.loading.set(false); },
    });
  }

  axeLabel(id: number): string {
    const a = this.axes().find(x => x.id === id);
    return a ? `${a.code} — ${a.libelle}` : String(id);
  }

  openForm(): void {
    this.editId.set(null);
    this.form = { code: '', libelle: '', axe_id: this.axes()[0]?.id ?? 0 };
    this.showForm.set(true);
  }

  edit(s: SectionAnalytique): void {
    this.editId.set(s.id);
    this.form = { code: s.code, libelle: s.libelle, axe_id: s.axe_id };
    this.showForm.set(true);
  }

  closeForm(): void { this.showForm.set(false); }

  save(): void {
    this.saving.set(true);
    const id = this.editId();
    const obs = id
      ? this.comptaApi.updateSection(id, this.form)
      : this.comptaApi.createSection(this.form);
    obs.subscribe({
      next: () => { this.load(); this.closeForm(); this.saving.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.saving.set(false); },
    });
  }

  remove(s: SectionAnalytique): void {
    if (!confirm(`Supprimer la section ${s.code} ?`)) return;
    this.comptaApi.deleteSection(s.id).subscribe({
      next: () => this.load(),
      error: (err: any) => this.error.set(getApiErrorMessage(err)),
    });
  }
}
