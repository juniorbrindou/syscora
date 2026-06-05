import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { ClasseComptable, CompteGeneral, PlanComptableInfo } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-pcg',
  standalone: true,
  imports: [FormsModule],
  template: `
    <div class="page-header">
      <div>
        <h1>Plan comptable général</h1>
        @if (plan()) {
          <p class="subtitle">Plan actif: <strong>{{ plan()!.plan }}</strong> — {{ plan()!.libelle }}</p>
        }
      </div>
      <div class="search-wrap">
        <input
          class="form-control"
          placeholder="Rechercher un compte (numéro / libellé)…"
          [ngModel]="search()"
          (ngModelChange)="onSearch($event)"
        />
      </div>
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }

    <div class="card">
      @if (loading()) {
        <p class="empty">Chargement du plan comptable…</p>
      } @else if (classes().length === 0) {
        <p class="empty">Aucune classe disponible.</p>
      } @else {
        <div class="tree">
          @for (classe of classes(); track classe.id) {
            <details [open]="true" class="classe">
              <summary>
                <span class="classe-num">Classe {{ classe.numero }}</span>
                <span class="classe-lib">{{ classe.libelle }}</span>
                <span class="count">{{ comptesByClasse(classe.id).length }} compte(s)</span>
              </summary>
              <div class="comptes">
                @for (compte of comptesByClasse(classe.id); track compte.id) {
                  <div class="compte-row">
                    <div class="compte-left">
                      <span class="numero">{{ compte.numero }}</span>
                      <span class="libelle">{{ compte.libelle }}</span>
                    </div>
                    <span class="badge">{{ compte.type }}</span>
                  </div>
                } @empty {
                  <div class="compte-empty">Aucun compte pour ce filtre.</div>
                }
              </div>
            </details>
          }
        </div>
      }
    </div>
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: #6b7280; font-size: 0.85rem; }
    .search-wrap { width: min(440px, 100%); }
    .form-control { width: 100%; border: 1px solid #d1d5db; border-radius: 6px; padding: 0.55rem 0.7rem; }
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .tree { display: flex; flex-direction: column; gap: 0.75rem; }
    .classe { border: 1px solid #e5e7eb; border-radius: 8px; overflow: hidden; }
    .classe summary { cursor: pointer; list-style: none; display: flex; align-items: center; gap: 0.6rem; padding: 0.7rem 0.9rem; background: #f9fafb; }
    .classe summary::-webkit-details-marker { display: none; }
    .classe-num { font-weight: 700; }
    .classe-lib { color: #4b5563; }
    .count { margin-left: auto; font-size: 0.75rem; color: #6b7280; }
    .comptes { padding: 0.25rem 0; }
    .compte-row { display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; padding: 0.55rem 0.9rem; border-top: 1px solid #f3f4f6; }
    .compte-row:hover { background: #f9fafb; }
    .compte-left { display: flex; align-items: baseline; gap: 0.6rem; min-width: 0; }
    .numero { font-family: monospace; font-weight: 600; color: #111827; }
    .libelle { color: #374151; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .badge { padding: 0.2rem 0.45rem; border-radius: 4px; background: #eef2ff; color: #4338ca; font-size: 0.7rem; font-weight: 600; }
    .compte-empty, .empty { color: #6b7280; text-align: center; padding: 0.8rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #fee2e2; border-left: 4px solid #ef4444; color: #991b1b; border-radius: 4px; }
    @media (max-width: 780px) {
      .page-header { flex-direction: column; }
      .card { padding: 0.75rem; }
    }
  `],
})
export class PcgPage implements OnInit {
  private api = inject(ApiService);

  plan = signal<PlanComptableInfo | null>(null);
  classes = signal<ClasseComptable[]>([]);
  comptes = signal<CompteGeneral[]>([]);
  loading = signal(false);
  error = signal('');
  search = signal('');

  ngOnInit(): void {
    this.loadHeader();
    this.loadTree();
  }

  loadHeader(): void {
    this.api.getPcgPlan().subscribe({
      next: (plan) => this.plan.set(plan),
      error: () => {},
    });
  }

  loadTree(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getClasses().subscribe({
      next: (classes) => {
        this.classes.set(classes);
        this.api.getComptesGeneraux({ limit: 500, search: this.search() || undefined }).subscribe({
          next: (res) => {
            this.comptes.set(res.data);
            this.loading.set(false);
          },
          error: (err) => {
            this.error.set(getApiErrorMessage(err, 'Impossible de charger les comptes.'));
            this.loading.set(false);
          },
        });
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les classes.'));
        this.loading.set(false);
      },
    });
  }

  onSearch(value: string): void {
    this.search.set(value);
    this.loadTree();
  }

  comptesByClasse(classeId: number): CompteGeneral[] {
    return this.comptes().filter(c => c.classe_id === classeId);
  }
}

