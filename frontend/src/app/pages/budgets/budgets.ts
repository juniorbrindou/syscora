import { Component, OnInit, inject, signal } from '@angular/core';
import { DecimalPipe, NgClass, PercentPipe } from '@angular/common';
import { ApiService } from '../../services/api.service';
import { Budget, BudgetVsReel } from '../../models';

@Component({
  selector: 'app-budgets',
  standalone: true,
  imports: [DecimalPipe, NgClass],
  template: `
    <div class="page-header">
      <h1>Budgets</h1>
    </div>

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
            <p class="empty">Aucun budget. Créez-en un via l'API.</p>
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
                </div>
              </div>
              <button class="btn btn-primary btn-sm" (click)="loadComparaison()">↻ Actualiser</button>
            </div>

            @if (loading()) { <div class="loading">Chargement…</div> }

            @if (comparaison()) {
              <div class="totaux">
                <div class="total-card">
                  <span class="total-card__label">Prévu</span>
                  <span class="total-card__value">{{ comparaison()!.total_prevu | number:'1.2-2' }} €</span>
                </div>
                <div class="total-card">
                  <span class="total-card__label">Réalisé</span>
                  <span class="total-card__value">{{ comparaison()!.total_realise | number:'1.2-2' }} €</span>
                </div>
                <div class="total-card" [class.total-card--ok]="comparaison()!.ecart_total >= 0" [class.total-card--nok]="comparaison()!.ecart_total < 0">
                  <span class="total-card__label">Écart</span>
                  <span class="total-card__value">{{ comparaison()!.ecart_total | number:'1.2-2' }} €</span>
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
                      <td class="text-right">{{ l.montant_prevu | number:'1.2-2' }}</td>
                      <td class="text-right">{{ l.montant_realise | number:'1.2-2' }}</td>
                      <td class="text-right" [class.ecart-ok]="l.ecart >= 0" [class.ecart-nok]="l.ecart < 0">
                        {{ l.ecart >= 0 ? '+' : '' }}{{ l.ecart | number:'1.2-2' }}
                      </td>
                      <td class="text-right">
                        @if (l.taux_realisation !== null && l.taux_realisation !== undefined) {
                          <span [class.taux-ok]="l.taux_realisation >= 100" [class.taux-warn]="l.taux_realisation < 100">
                            {{ l.taux_realisation | number:'1.0-0' }}%
                          </span>
                        } @else { — }
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            }
          </div>
        } @else {
          <div class="card empty-card">
            <p>Sélectionnez un budget pour voir la comparaison budget/réalisé.</p>
          </div>
        }
      </div>
    </div>
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .layout { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 1rem; min-width: 0; }
    .card { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
    .card-title { font-size: 1rem; font-weight: 600; margin-bottom: 1rem; }
    .budget-item { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem; border-radius: 6px; cursor: pointer; margin-bottom: 0.5rem; border: 2px solid transparent; }
    .budget-item:hover { background: #f9fafb; }
    .budget-item--selected { border-color: #3b82f6; background: #eff6ff; }
    .budget-item__main { display: flex; flex-direction: column; gap: 0.25rem; min-width: 0; }
    .budget-item__name { font-weight: 600; font-size: 0.875rem; }
    .budget-item__meta { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .budget-item__exercice { font-size: 0.75rem; color: #6b7280; font-weight: 500; }
    .badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.7rem; font-weight: 500; }
    .badge--active { background: #d1fae5; color: #065f46; }
    .badge--locked { background: #fef3c7; color: #92400e; }
    .badge--annuel { background: #dbeafe; color: #1e40af; }
    .badge--trimestriel { background: #ede9fe; color: #5b21b6; }
    .badge--mensuel { background: #fce7f3; color: #9d174d; }
    .comparaison-title h2 { margin: 0; font-size: 1rem; font-weight: 700; }
    .comparaison-meta { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-top: 0.35rem; }
    .comparaison-subtitle { font-size: 0.8rem; color: #6b7280; }
    .comparaison-header { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1rem; }
    .comparaison-header h2 { font-size: 1rem; font-weight: 700; margin: 0; }
    .totaux { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }
    .total-card { background: #f9fafb; border-radius: 6px; padding: 1rem; text-align: center; }
    .total-card--ok { background: #d1fae5; }
    .total-card--nok { background: #fee2e2; }
    .total-card__label { display: block; font-size: 0.75rem; color: #6b7280; margin-bottom: 0.25rem; }
    .total-card__value { display: block; font-size: 1.1rem; font-weight: 700; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.5rem 0.75rem; text-align: left; border-bottom: 1px solid #f3f4f6; }
    .table th { font-weight: 600; color: #6b7280; font-size: 0.75rem; text-transform: uppercase; }
    .text-right { text-align: right; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .ecart-ok { color: #16a34a; }
    .ecart-nok { color: #dc2626; }
    .taux-ok { color: #16a34a; font-weight: 600; }
    .taux-warn { color: #f59e0b; }
    .loading { text-align: center; padding: 2rem; color: #6b7280; }
    .empty { color: #9ca3af; font-size: 0.875rem; }
    .empty-card { text-align: center; color: #6b7280; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-primary { background: #3b82f6; color: white; }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }

    @media (max-width: 900px) {
      .layout { grid-template-columns: 1fr; }
      .budgets-list { min-width: 0; }
      .budget-item { gap: 0.75rem; }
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
  private api = inject(ApiService);

  budgets = signal<Budget[]>([]);
  selectedBudget = signal<Budget | null>(null);
  comparaison = signal<BudgetVsReel | null>(null);
  loading = signal(false);

  ngOnInit(): void {
    this.api.getBudgets().subscribe(r => this.budgets.set(r.data));
  }

  selectBudget(b: Budget): void {
    this.selectedBudget.set(b);
    this.loadComparaison();
  }

  loadComparaison(): void {
    if (!this.selectedBudget()) return;
    this.loading.set(true);
    this.api.getBudgetComparaison(this.selectedBudget()!.id).subscribe({
      next: c => { this.comparaison.set(c); this.loading.set(false); },
      error: () => { this.loading.set(false); },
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
