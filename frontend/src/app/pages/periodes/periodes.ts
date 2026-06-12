import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DatePipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { AuthService } from '../../services/auth.service';
import { PeriodeComptable } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-periodes',
  standalone: true,
  imports: [FormsModule, DatePipe, NgClass],
  template: `
    <div class="page-header">
      <div>
        <h1>Périodes comptables</h1>
        <p class="subtitle">Clôture et réouverture des périodes d'exercice</p>
      </div>
      @if (canWrite()) {
        <button class="btn btn-primary" (click)="showForm.update(v => !v)">
          {{ showForm() ? 'Fermer le formulaire' : '+ Nouvelle période' }}
        </button>
      }
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }

    @if (showForm() && canWrite()) {
      <div class="card mb-4">
        <h2 class="card-title">Créer une période</h2>
        <div class="form-grid">
          <div class="form-group">
            <label>Libellé</label>
            <input class="form-control" [(ngModel)]="form.libelle" placeholder="T1 2026" />
          </div>
          <div class="form-group">
            <label>Exercice</label>
            <input class="form-control" type="number" [(ngModel)]="form.exercice" />
          </div>
          <div class="form-group">
            <label>Mois début</label>
            <input class="form-control" type="number" min="1" max="12" [(ngModel)]="form.mois_debut" />
          </div>
          <div class="form-group">
            <label>Mois fin</label>
            <input class="form-control" type="number" min="1" max="12" [(ngModel)]="form.mois_fin" />
          </div>
        </div>
        <button class="btn btn-primary" (click)="create()" [disabled]="saving()">
          {{ saving() ? 'Création…' : 'Créer la période' }}
        </button>
      </div>
    }

    <div class="card">
      <div class="filter-row">
        <input class="form-control year" type="number" [ngModel]="exerciceFilter()" (ngModelChange)="onExerciceFilter($event)" />
      </div>

      @if (loading()) {
        <p class="empty">Chargement…</p>
      } @else if (periodes().length === 0) {
        <p class="empty">Aucune période trouvée.</p>
      } @else {
        <table class="table">
          <thead>
          <tr>
            <th>Libellé</th>
            <th>Exercice</th>
            <th>Période</th>
            <th>Statut</th>
            <th>Clôturée le</th>
            @if (canWrite()) { <th>Actions</th> }
          </tr>
          </thead>
          <tbody>
            @for (p of periodes(); track p.id) {
              <tr>
                <td>{{ p.libelle }}</td>
                <td>{{ p.exercice }}</td>
                <td>M{{ p.mois_debut }} → M{{ p.mois_fin }}</td>
                <td>
                  <span class="badge" [ngClass]="p.is_closed ? 'badge--closed' : 'badge--open'">
                    {{ p.is_closed ? 'Clôturée' : 'Ouverte' }}
                  </span>
                </td>
                <td>{{ p.closed_at ? (p.closed_at | date:'dd/MM/yyyy HH:mm') : '—' }}</td>
                @if (canWrite()) {
                  <td class="actions">
                    @if (!p.is_closed) {
                      <button class="btn btn-secondary btn-sm" (click)="cloturer(p)" [disabled]="saving()">Clôturer</button>
                    } @else {
                      <button class="btn btn-secondary btn-sm" (click)="reouvrir(p)" [disabled]="saving()">Réouvrir</button>
                    }
                  </td>
                }
              </tr>
            }
          </tbody>
        </table>
      }
    </div>
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: #6b7280; font-size: 0.85rem; }
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .card-title { margin: 0 0 1rem; font-size: 1rem; }
    .mb-4 { margin-bottom: 1rem; }
    .form-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.75rem; margin-bottom: 1rem; }
    .form-group label { display: block; margin-bottom: 0.35rem; font-size: 0.8rem; font-weight: 600; }
    .form-control { width: 100%; border: 1px solid #d1d5db; border-radius: 6px; padding: 0.5rem 0.65rem; box-sizing: border-box; }
    .filter-row { margin-bottom: 0.75rem; }
    .year { max-width: 140px; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.65rem; border-bottom: 1px solid #f3f4f6; text-align: left; }
    .table th { font-size: 0.75rem; text-transform: uppercase; color: #6b7280; }
    .badge { padding: 0.2rem 0.55rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--open { background: #dcfce7; color: #166534; }
    .badge--closed { background: #fee2e2; color: #991b1b; }
    .empty { color: #6b7280; text-align: center; margin: 0.75rem 0; }
    .actions { white-space: nowrap; }
    .btn { border: none; border-radius: 6px; padding: 0.5rem 1rem; cursor: pointer; font-weight: 500; }
    .btn-primary { background: #2563eb; color: white; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.75rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #fee2e2; border-left: 4px solid #ef4444; color: #991b1b; border-radius: 4px; }
    @media (max-width: 900px) {
      .form-grid { grid-template-columns: 1fr 1fr; }
      .page-header { flex-direction: column; }
      .card { overflow-x: auto; }
      .table { min-width: 760px; }
    }
  `],
})
export class PeriodesPage implements OnInit {
  private comptaApi = inject(ComptaApiService);
  private auth = inject(AuthService);

  periodes = signal<PeriodeComptable[]>([]);
  loading = signal(false);
  saving = signal(false);
  error = signal('');
  showForm = signal(false);
  exerciceFilter = signal(new Date().getFullYear());
  canWrite = computed(() => this.auth.user()?.permissions?.includes('periodes.write') ?? false);

  form = {
    libelle: '',
    exercice: new Date().getFullYear(),
    mois_debut: 1,
    mois_fin: 3,
  };

  ngOnInit(): void {
    this.load();
  }

  onExerciceFilter(year: number): void {
    this.exerciceFilter.set(Number(year));
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.comptaApi.getPeriodes(0, 100, this.exerciceFilter()).subscribe({
      next: (res: any) => {
        this.periodes.set(res.data);
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les périodes.'));
        this.loading.set(false);
      },
    });
  }

  create(): void {
    this.saving.set(true);
    this.error.set('');
    this.comptaApi.createPeriode(this.form).subscribe({
      next: () => {
        this.saving.set(false);
        this.showForm.set(false);
        this.form.libelle = '';
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Création impossible.'));
        this.saving.set(false);
      },
    });
  }

  cloturer(periode: PeriodeComptable): void {
    if (!confirm(`Clôturer la période ${periode.libelle} ?`)) return;
    this.saving.set(true);
    this.comptaApi.cloturerPeriode(periode.id).subscribe({
      next: () => {
        this.saving.set(false);
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Clôture impossible.'));
        this.saving.set(false);
      },
    });
  }

  reouvrir(periode: PeriodeComptable): void {
    const motif = prompt(`Motif de réouverture pour "${periode.libelle}" (min 10 caractères)`, '');
    if (!motif) return;
    this.saving.set(true);
    this.comptaApi.reouvrirPeriode(periode.id, motif).subscribe({
      next: () => {
        this.saving.set(false);
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Réouverture impossible.'));
        this.saving.set(false);
      },
    });
  }
}

