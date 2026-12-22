import { Component, OnInit, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { DatePipe, DecimalPipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { BudgetApiService } from '../../services/api/budget-api.service';
import { Budget, BudgetVsReel, CompteGeneral, RevisionBudget } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-budgets',
  standalone: true,
  imports: [MontantPipe, DecimalPipe, DatePipe, NgClass, FormsModule],
  template: `
    <div class="page-header">
      <div>
        <h1>Budgets</h1>
        <p class="subtitle">Suivi budgétaire, verrouillage et révisions</p>
      </div>
      <button class="btn btn-primary" (click)="openCreate()">
        + Nouveau budget
      </button>
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }

    <div class="layout">
      <div class="budgets-list">
        <div class="card">
          <h2 class="card-title">Mes budgets</h2>
          @for (b of budgets(); track b.id) {
            <div class="budget-item" [class.budget-item--selected]="selectedBudget()?.id === b.id" (click)="selectBudget(b)">
              <div class="budget-item__main">
                <span class="budget-item__name">{{ b.libelle }}</span>
                <div class="budget-item__meta">
                  <span class="budget-item__exercice">{{ b.exercice }}</span>
                  <span class="badge" [ngClass]="typeBadgeClass(b.type)">{{ typeLabel(b.type) }}</span>
                </div>
              </div>
              <span class="badge" [class.badge--locked]="b.is_locked" [class.badge--active]="!b.is_locked">
                {{ b.is_locked ? 'Verrouillé' : 'Actif' }}
              </span>
            </div>
          }
          @if (budgets().length === 0) {
            <p class="empty">Aucun budget.</p>
          }
        </div>
      </div>

      <div class="comparaison">
        @if (selectedBudget()) {
          <div class="card">
            <div class="comparaison-header">
              <div class="comparaison-title">
                <h2>{{ selectedBudget()!.libelle }}</h2>
                <div class="comparaison-meta">
                  <span class="budget-item__exercice">{{ selectedBudget()!.exercice }}</span>
                  <span class="badge" [ngClass]="typeBadgeClass(selectedBudget()!.type)">{{ typeLabel(selectedBudget()!.type) }}</span>
                  <span class="comparaison-subtitle">Comparaison Budget/Réalisé</span>
                  @if (comparaison()?.meta?.approximation_analytique) {
                    <span class="badge badge--approx">Approximation analytique</span>
                  }
                </div>
              </div>
              <div class="actions">
                <button class="btn btn-primary btn-sm" (click)="loadComparaison()">Actualiser</button>
                @if (!selectedBudget()!.is_locked) {
                  <button class="btn btn-secondary btn-sm" (click)="lockSelected()" [disabled]="saving()">Verrouiller</button>
                } @else {
                  <button class="btn btn-secondary btn-sm" (click)="toggleRevisionForm()">
                    {{ showRevisionForm() ? 'Fermer révision' : '+ Révision' }}
                  </button>
                }
              </div>
            </div>

            @if (loading()) { <div class="loading">Chargement…</div> }

            @if (showRevisionForm() && selectedBudget()!.is_locked) {
              <div class="revision-form">
                <h3>Nouvelle révision</h3>
                <div class="form-row">
                  <input class="form-control" [(ngModel)]="revisionForm.libelle" placeholder="Libellé de la révision" />
                  <input class="form-control" [(ngModel)]="revisionForm.commentaire" placeholder="Commentaire (optionnel)" />
                </div>
                <div class="form-row">
                  <select class="form-control" [(ngModel)]="revisionForm.compte_id">
                    @for (c of comptes(); track c.id) {
                      <option [ngValue]="c.id">{{ c.numero }} — {{ c.libelle }}</option>
                    }
                  </select>
                  <input class="form-control" type="number" min="0" step="0.01" [(ngModel)]="revisionForm.montant_apres" placeholder="Montant après" />
                  <select class="form-control" [(ngModel)]="revisionForm.action">
                    <option value="MODIFICATION">Modification</option>
                    <option value="AJOUT">Ajout</option>
                    <option value="SUPPRESSION">Suppression</option>
                  </select>
                </div>
                <button class="btn btn-primary btn-sm" (click)="createRevision()" [disabled]="saving()">
                  {{ saving() ? 'Création…' : 'Créer la révision' }}
                </button>
              </div>
            }

            @if (comparaison()) {
              <div class="totaux">
                <div class="total-card">
                  <span class="total-card__label">Prévu</span>
                  <span class="total-card__value">{{ comparaison()!.total_prevu | montant }}</span>
                </div>
                <div class="total-card">
                  <span class="total-card__label">Réalisé</span>
                  <span class="total-card__value">{{ comparaison()!.total_realise | montant }}</span>
                </div>
                <div class="total-card" [class.total-card--ok]="ecartFavorable() >= 0" [class.total-card--nok]="ecartFavorable() < 0">
                  <span class="total-card__label">Écart</span>
                  <span class="total-card__value">{{ comparaison()!.ecart_total | montant }}</span>
                </div>
              </div>

              <table class="table">
                <thead>
                  <tr><th>Compte</th><th>Libellé</th><th class="text-right">Prévu</th><th class="text-right">Réalisé</th><th class="text-right">Écart</th><th class="text-right">Taux</th></tr>
                </thead>
                <tbody>
                  @for (l of comparaison()!.lignes; track l.compte_id) {
                    <tr>
                      <td class="mono">{{ l.compte_numero }}</td>
                      <td>{{ l.compte_libelle }}</td>
                      <td class="text-right">{{ l.montant_prevu | montant:false }}</td>
                      <td class="text-right">{{ l.montant_realise | montant:false }}</td>
                      <td class="text-right" [class.ecart-ok]="favorable(l) >= 0" [class.ecart-nok]="favorable(l) < 0">
                        {{ l.ecart >= 0 ? '+' : '' }}{{ l.ecart | montant:false }}
                      </td>
                      <td class="text-right">
                        @if (l.taux_realisation !== null && l.taux_realisation !== undefined) {
                          <span [class.taux-ok]="favorable(l) >= 0" [class.taux-warn]="favorable(l) < 0">
                            {{ l.taux_realisation | number:'1.0-0' }}%
                          </span>
                        } @else { — }
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            }

            <div class="revisions">
              <h3>Révisions</h3>
              @if (revisions().length === 0) {
                <p class="empty">Aucune révision.</p>
              } @else {
                <table class="table table--small">
                  <thead>
                    <tr><th>Numéro</th><th>Libellé</th><th>Statut</th><th>Date</th><th>Actions</th></tr>
                  </thead>
                  <tbody>
                    @for (r of revisions(); track r.id) {
                      <tr>
                        <td class="mono">{{ r.numero }}</td>
                        <td>{{ r.libelle }}</td>
                        <td><span class="badge">{{ r.statut }}</span></td>
                        <td>{{ r.created_at | date:'dd/MM/yyyy HH:mm' }}</td>
                        <td class="actions">
                          @if (r.statut === 'BROUILLON') {
                            <button class="btn btn-secondary btn-sm" (click)="validerRevision(r.id)">Valider</button>
                            <button class="btn btn-secondary btn-sm" (click)="annulerRevision(r.id)">Annuler</button>
                          }
                        </td>
                      </tr>
                    }
                  </tbody>
                </table>
              }
            </div>
          </div>
        } @else {
          <div class="card empty-card">
            <p>Sélectionnez un budget pour voir la comparaison budget/réalisé.</p>
          </div>
        }
      </div>
    </div>

    @if (showCreateForm()) {
      <div class="modal-backdrop" (click)="showCreateForm.set(false)"></div>
      <div class="modal">
        <h2>Nouveau budget</h2>
        <div class="form-row">
          <input class="form-control" [(ngModel)]="createForm.libelle" placeholder="Libellé" />
          <input class="form-control" type="number" [(ngModel)]="createForm.exercice" />
          <select class="form-control" [(ngModel)]="createForm.type">
            <option value="ANNUEL">Annuel</option>
            <option value="TRIMESTRIEL">Trimestriel</option>
            <option value="MENSUEL">Mensuel</option>
          </select>
        </div>
        <div class="form-row">
          <select class="form-control" [(ngModel)]="createForm.ligne_compte_id">
            @for (c of comptes(); track c.id) {
              <option [ngValue]="c.id">{{ c.numero }} — {{ c.libelle }}</option>
            }
          </select>
          <input class="form-control" type="number" min="0" step="0.01" [(ngModel)]="createForm.ligne_montant" placeholder="Montant prévu" />
        </div>
        @if (error()) { <div class="alert-error">{{ error() }}</div> }
        <div class="modal-actions">
          <button class="btn btn-secondary" (click)="showCreateForm.set(false)">Annuler</button>
          <button class="btn btn-primary" (click)="createBudget()" [disabled]="saving()">
            {{ saving() ? 'Création…' : 'Créer le budget' }}
          </button>
        </div>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .layout { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 1rem; min-width: 0; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
    .card-title { font-size: 1rem; font-weight: 600; margin-bottom: 1rem; }
    .budget-item { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem; border-radius: 4px; cursor: pointer; margin-bottom: 0.5rem; border: 2px solid transparent; }
    .budget-item:hover { background: var(--bg-hover); }
    .budget-item--selected { border-color: var(--primary); background: var(--primary-bg); }
    .budget-item__main { display: flex; flex-direction: column; gap: 0.25rem; min-width: 0; }
    .budget-item__name { font-weight: 600; font-size: 0.875rem; }
    .budget-item__meta { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .budget-item__exercice { font-size: 0.75rem; color: var(--text-secondary); font-weight: 500; }
    .badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.7rem; font-weight: 500; }
    .badge--active { background: var(--success-bg); color: var(--success); }
    .badge--locked { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--annuel { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--trimestriel { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--mensuel { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--approx { background: var(--primary-bg); color: var(--primary-dark); }
    .comparaison-title h2 { margin: 0; font-size: 1rem; font-weight: 700; }
    .comparaison-meta { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-top: 0.35rem; }
    .comparaison-subtitle { font-size: 0.8rem; color: var(--text-secondary); }
    .comparaison-header { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1rem; }
    .actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .comparaison-header h2 { font-size: 1rem; font-weight: 700; margin: 0; }
    .revision-form { background: var(--bg-hover); border: 1px solid var(--border-light); border-radius: 4px; padding: 0.75rem; margin-bottom: 1rem; }
    .revision-form h3 { margin: 0 0 0.6rem; font-size: 0.95rem; }
    .revisions { margin-top: 1rem; }
    .revisions h3 { margin: 0 0 0.6rem; font-size: 0.95rem; }
    .totaux { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }
    .total-card { background: var(--bg-hover); border-radius: 4px; padding: 1rem; text-align: center; }
    .total-card--ok { background: var(--success-bg); }
    .total-card--nok { background: var(--danger-bg); }
    .total-card__label { display: block; font-size: 0.75rem; color: var(--text-secondary); margin-bottom: 0.25rem; }
    .total-card__value { display: block; font-size: 1.1rem; font-weight: 700; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.5rem 0.75rem; text-align: left; border-bottom: 1px solid var(--neutral-bg); }
    .table th { font-weight: 600; color: var(--text-secondary); font-size: 0.75rem; }
    .table--small th, .table--small td { padding: 0.45rem 0.6rem; }
    .text-right { text-align: right; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .ecart-ok { color: var(--success); }
    .ecart-nok { color: var(--danger); }
    .taux-ok { color: var(--success); font-weight: 600; }
    .taux-warn { color: var(--primary); }
    .loading { text-align: center; padding: 2rem; color: var(--text-secondary); }
    .empty { color: var(--text-tertiary); font-size: 0.875rem; }
    .empty-card { text-align: center; color: var(--text-secondary); }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }
    .form-row { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; margin-bottom: 0.6rem; }
    .form-control { width: 100%; border: 1px solid var(--border-color); border-radius: 4px; padding: 0.45rem 0.6rem; box-sizing: border-box; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.4); z-index: 50; }
    .modal .alert-error { margin-bottom: 0.6rem; }
    .modal { position: fixed; inset: auto 50% 8% auto; transform: translateX(50%); background: var(--bg-card); padding: 1rem; border-radius: 4px; width: min(760px, 94vw); z-index: 51; box-shadow: 0 20px 40px rgba(0,0,0,.25); }
    .modal h2 { margin: 0 0 0.8rem; font-size: 1.1rem; }
    .modal-actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger); border-radius: 4px; color: var(--danger); font-size: 0.875rem; }

    @media (max-width: 900px) {
      .layout { grid-template-columns: 1fr; }
      .budgets-list { min-width: 0; }
      .budget-item { gap: 0.75rem; }
      .form-row { grid-template-columns: 1fr; }
      .modal { inset: auto 3% 3% 3%; transform: none; width: auto; }
    }

    @media (max-width: 640px) {
      .page-header,
      .comparaison-header {
        align-items: stretch;
        flex-direction: column;
      }

      .card { padding: 1rem; overflow-x: auto; -webkit-overflow-scrolling: touch; }
      .totaux { grid-template-columns: 1fr; gap: 0.75rem; }
      .table { min-width: 680px; }
      .btn { justify-content: center; width: 100%; }
    }
  `],
})
export class BudgetsPage implements OnInit {
  private comptaApi = inject(ComptaApiService);
  private budgetApi = inject(BudgetApiService);

  budgets = signal<Budget[]>([]);
  revisions = signal<RevisionBudget[]>([]);
  comptes = signal<CompteGeneral[]>([]);
  selectedBudget = signal<Budget | null>(null);
  comparaison = signal<BudgetVsReel | null>(null);
  loading = signal(false);
  saving = signal(false);
  error = signal('');
  showCreateForm = signal(false);
  showRevisionForm = signal(false);

  createForm = {
    libelle: '',
    exercice: new Date().getFullYear(),
    type: 'ANNUEL',
    ligne_compte_id: 0,
    ligne_montant: 0,
  };

  revisionForm: {
    libelle: string;
    commentaire: string;
    compte_id: number;
    montant_apres: number;
    action: 'MODIFICATION' | 'AJOUT' | 'SUPPRESSION';
  } = {
    libelle: '',
    commentaire: '',
    compte_id: 0,
    montant_apres: 0,
    action: 'MODIFICATION',
  };

  ngOnInit(): void {
    this.comptaApi.getComptesGeneraux({ limit: 500 }).subscribe({
      next: (r: any) => {
        this.comptes.set(r.data);
        if (r.data.length && this.createForm.ligne_compte_id === 0) {
          this.createForm.ligne_compte_id = r.data[0].id;
          this.revisionForm.compte_id = r.data[0].id;
        }
      },
    });
    this.loadBudgets();
  }

  loadBudgets(): void {
    this.budgetApi.getBudgets().subscribe({
      next: (r: any) => {
        this.budgets.set(r.data);
        if (!this.selectedBudget() && r.data.length) this.selectBudget(r.data[0]);
      },
      error: (err: any) => this.error.set(getApiErrorMessage(err, 'Impossible de charger les budgets.')),
    });
  }

  selectBudget(b: Budget): void {
    this.selectedBudget.set(b);
    this.showRevisionForm.set(false);
    this.loadComparaison();
    this.loadRevisions();
  }

  loadComparaison(): void {
    if (!this.selectedBudget()) return;
    this.loading.set(true);
    this.error.set('');
    this.budgetApi.getBudgetComparaison(this.selectedBudget()!.id).subscribe({
      next: c => { this.comparaison.set(c); this.loading.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err, 'Comparaison indisponible.')); this.loading.set(false); },
    });
  }

  loadRevisions(): void {
    const budget = this.selectedBudget();
    if (!budget) return;
    this.budgetApi.listBudgetRevisions(budget.id).subscribe({
      next: (r: any) => this.revisions.set(r.data),
      error: () => this.revisions.set([]),
    });
  }

  openCreate(): void {
    this.error.set('');
    this.showCreateForm.set(true);
  }

  /** Écart vu comme « favorable » : sur un compte de charge (classe 6), dépasser le prévu est défavorable. */
  favorable(l: { compte_numero: string; ecart: number }): number {
    return l.compte_numero.startsWith('6') ? -Number(l.ecart) : Number(l.ecart);
  }

  ecartFavorable(): number {
    return (this.comparaison()?.lignes ?? []).reduce((s, l) => s + this.favorable(l), 0);
  }

  createBudget(): void {
    if (!this.createForm.libelle || !this.createForm.ligne_compte_id) { this.error.set('Renseignez le libellé et le compte du budget.'); return; }
    this.error.set('');
    this.saving.set(true);
    this.budgetApi.createBudget({
      libelle: this.createForm.libelle,
      exercice: this.createForm.exercice,
      type: this.createForm.type,
      lignes: [{
        compte_id: this.createForm.ligne_compte_id,
        montant_prevu: this.createForm.ligne_montant,
      }],
    }).subscribe({
      next: (budget) => {
        this.saving.set(false);
        this.showCreateForm.set(false);
        this.createForm.libelle = '';
        this.createForm.ligne_montant = 0;
        this.loadBudgets();
        this.selectBudget(budget);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Création du budget impossible.'));
        this.saving.set(false);
      },
    });
  }

  lockSelected(): void {
    const budget = this.selectedBudget();
    if (!budget) return;
    this.saving.set(true);
    this.budgetApi.lockBudget(budget.id).subscribe({
      next: () => {
        this.saving.set(false);
        budget.is_locked = true;
        this.selectedBudget.set({ ...budget });
        this.loadBudgets();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Verrouillage impossible.'));
        this.saving.set(false);
      },
    });
  }

  toggleRevisionForm(): void {
    this.showRevisionForm.update(v => !v);
    const first = this.selectedBudget()?.lignes?.[0];
    if (first) {
      this.revisionForm.compte_id = first.compte_id;
      this.revisionForm.montant_apres = first.montant_prevu;
    }
  }

  createRevision(): void {
    const budget = this.selectedBudget();
    if (!budget || !this.revisionForm.libelle) { this.error.set('Renseignez le libellé de la révision.'); return; }
    this.error.set('');
    this.saving.set(true);
    this.budgetApi.createBudgetRevision(budget.id, {
      libelle: this.revisionForm.libelle,
      commentaire: this.revisionForm.commentaire || undefined,
      lignes: [{
        compte_id: this.revisionForm.compte_id,
        montant_apres: this.revisionForm.montant_apres,
        action: this.revisionForm.action,
      }],
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.revisionForm.libelle = '';
        this.revisionForm.commentaire = '';
        this.loadRevisions();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Création de la révision impossible.'));
        this.saving.set(false);
      },
    });
  }

  validerRevision(id: number): void {
    this.saving.set(true);
    this.budgetApi.validerBudgetRevision(id).subscribe({
      next: () => {
        this.saving.set(false);
        this.loadRevisions();
        this.loadComparaison();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Validation impossible.'));
        this.saving.set(false);
      },
    });
  }

  annulerRevision(id: number): void {
    this.saving.set(true);
    this.budgetApi.annulerBudgetRevision(id).subscribe({
      next: () => {
        this.saving.set(false);
        this.loadRevisions();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Annulation impossible.'));
        this.saving.set(false);
      },
    });
  }

  typeBadgeClass(type: string): string {
    return {
      ANNUEL: 'badge--annuel',
      TRIMESTRIEL: 'badge--trimestriel',
      MENSUEL: 'badge--mensuel',
    }[type] ?? 'badge--annuel';
  }

  typeLabel(type: string): string {
    return {
      ANNUEL: 'Annuel',
      TRIMESTRIEL: 'Trimestriel',
      MENSUEL: 'Mensuel',
    }[type] ?? type;
  }
}
