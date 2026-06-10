import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { ChartWrapperComponent } from '../../components/ui/chart-wrapper';
import {
  AxeAnalytique, BalanceAnalytiqueResponse, Budget, BudgetReelResponse,
  EvolutionNn1Response, ExerciceComptable, ExportFormat, PnlAnalytiqueResponse, PnlLigne,
} from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

type Onglet = 'pnl' | 'balance' | 'budget-reel';

interface GroupePnl {
  axeLabel: string;
  lignes: PnlLigne[];
  charges: number;
  produits: number;
  solde: number;
}

@Component({
  selector: 'app-rapports-analytiques',
  standalone: true,
  imports: [FormsModule, NgClass, RouterLink, ChartWrapperComponent],
  template: `
    <div class="page-header">
      <div>
        <h1>Rapports analytiques</h1>
        <p class="subtitle">Compte de résultat par axe et balance analytique segmentée</p>
      </div>
    </div>

    <div class="tabs">
      <button class="tab" [class.tab--active]="onglet() === 'pnl'" (click)="onglet.set('pnl')">Compte de résultat</button>
      <button class="tab" [class.tab--active]="onglet() === 'balance'" (click)="onglet.set('balance')">Balance analytique</button>
      <button class="tab" [class.tab--active]="onglet() === 'budget-reel'" (click)="activerBudgetReel()">Budget vs Réel</button>
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }

    <!-- ── Onglet P&L ────────────────────────────────────────────────────── -->
    @if (onglet() === 'pnl') {
      <div class="card mb-4">
        <div class="filters">
          <div class="form-group">
            <label>Du</label>
            <input class="form-control" type="date" [(ngModel)]="filtres.date_debut" />
          </div>
          <div class="form-group">
            <label>Au</label>
            <input class="form-control" type="date" [(ngModel)]="filtres.date_fin" />
          </div>
          <div class="form-group">
            <label>Axe</label>
            <select class="form-control" [(ngModel)]="filtres.axe_id">
              <option [ngValue]="undefined">Tous les axes</option>
              @for (a of axes(); track a.id) {
                <option [ngValue]="a.id">{{ a.code }} — {{ a.libelle }}</option>
              }
            </select>
          </div>
          <div class="form-group">
            <label>Regrouper par</label>
            <div class="radio-row">
              <label><input type="radio" name="groupe" value="AXE" [(ngModel)]="filtres.groupe_par" /> Axe</label>
              <label><input type="radio" name="groupe" value="COMPTE" [(ngModel)]="filtres.groupe_par" /> Compte</label>
            </div>
          </div>
          <div class="form-group form-group--actions">
            <button class="btn btn-primary" (click)="chargerPnl()" [disabled]="loading()">
              {{ loading() ? 'Chargement…' : 'Actualiser' }}
            </button>
            <div class="export-split">
              <button class="btn btn-secondary" (click)="exporterPnl('xlsx')" [disabled]="exporting()">Exporter Excel</button>
              <button class="btn btn-secondary" (click)="exporterPnl('csv')" [disabled]="exporting()">CSV</button>
            </div>
          </div>
        </div>
      </div>

      @if (pnl(); as p) {
        <div class="kpi-row">
          <div class="kpi kpi--charges">
            <span class="kpi-label">Total charges</span>
            <span class="kpi-value">{{ fmt(p.totaux.total_charges) }}</span>
          </div>
          <div class="kpi kpi--produits">
            <span class="kpi-label">Total produits</span>
            <span class="kpi-value">{{ fmt(p.totaux.total_produits) }}</span>
          </div>
          <div class="kpi" [ngClass]="p.totaux.resultat_net >= 0 ? 'kpi--produits' : 'kpi--charges'">
            <span class="kpi-label">Résultat net</span>
            <span class="kpi-value">{{ fmt(p.totaux.resultat_net) }}</span>
          </div>
        </div>

        <div class="card">
          @if (loading()) {
            <p class="empty">Chargement…</p>
          } @else if (p.lignes.length === 0) {
            <p class="empty">Aucune écriture analytique sur cette période.</p>
          } @else {
            <table class="table">
              <thead>
              <tr>
                <th>Axe</th>
                <th>Compte</th>
                <th>Type</th>
                <th class="num">Charges</th>
                <th class="num">Produits</th>
                <th class="num">Solde</th>
              </tr>
              </thead>
              <tbody>
                @for (g of groupesPnl(); track g.axeLabel) {
                  @for (l of g.lignes; track l.compte_id + '-' + (l.axe_id ?? 0)) {
                    <tr>
                      <td>{{ l.axe_code ?? '—' }}</td>
                      <td>{{ l.compte_code }} — {{ l.compte_nom }}</td>
                      <td>
                        <span class="badge" [ngClass]="typeBadge(l.compte_type)">{{ l.compte_type }}</span>
                      </td>
                      <td class="num">{{ fmt(l.charges) }}</td>
                      <td class="num">{{ fmt(l.produits) }}</td>
                      <td class="num" [class.negatif]="l.solde < 0">{{ fmt(l.solde) }}</td>
                    </tr>
                  }
                  @if (filtres.groupe_par === 'AXE') {
                    <tr class="subtotal">
                      <td colspan="3">Sous-total {{ g.axeLabel }}</td>
                      <td class="num">{{ fmt(g.charges) }}</td>
                      <td class="num">{{ fmt(g.produits) }}</td>
                      <td class="num" [class.negatif]="g.solde < 0">{{ fmt(g.solde) }}</td>
                    </tr>
                  }
                }
              </tbody>
              <tfoot>
              <tr class="total">
                <td colspan="3">Total général</td>
                <td class="num">{{ fmt(p.totaux.total_charges) }}</td>
                <td class="num">{{ fmt(p.totaux.total_produits) }}</td>
                <td class="num" [class.negatif]="p.totaux.resultat_net < 0">
                  {{ fmt(p.totaux.resultat_net) }}
                </td>
              </tr>
              </tfoot>
            </table>
          }
        </div>
      }
    }

    <!-- ── Onglet Balance ────────────────────────────────────────────────── -->
    @if (onglet() === 'balance') {
      <div class="card mb-4">
        <div class="filters">
          <div class="form-group">
            <label>Du</label>
            <input class="form-control" type="date" [(ngModel)]="filtres.date_debut" />
          </div>
          <div class="form-group">
            <label>Au</label>
            <input class="form-control" type="date" [(ngModel)]="filtres.date_fin" />
          </div>
          <div class="form-group">
            <label>Axe</label>
            <select class="form-control" [(ngModel)]="filtres.axe_id">
              <option [ngValue]="undefined">Tous les axes</option>
              @for (a of axes(); track a.id) {
                <option [ngValue]="a.id">{{ a.code }} — {{ a.libelle }}</option>
              }
            </select>
          </div>
          <div class="form-group">
            <label>Type de compte</label>
            <select class="form-control" [(ngModel)]="filtres.compte_type">
              <option [ngValue]="undefined">Tous</option>
              <option value="CHARGE">Charges</option>
              <option value="PRODUIT">Produits</option>
              <option value="NEUTRE">Neutres</option>
            </select>
          </div>
          <div class="form-group">
            <label class="checkbox-label">
              <input type="checkbox" [(ngModel)]="filtres.avec_solde_nul" />
              Inclure les soldes zéro
            </label>
          </div>
          <div class="form-group form-group--actions">
            <button class="btn btn-primary" (click)="chargerBalance()" [disabled]="loading()">
              {{ loading() ? 'Chargement…' : 'Actualiser' }}
            </button>
            <div class="export-split">
              <button class="btn btn-secondary" (click)="exporterBalance('xlsx')" [disabled]="exporting()">Exporter Excel</button>
              <button class="btn btn-secondary" (click)="exporterBalance('csv')" [disabled]="exporting()">CSV</button>
            </div>
          </div>
        </div>
      </div>

      @if (balance(); as b) {
        <div class="equilibre" [ngClass]="b.totaux.equilibre ? 'equilibre--ok' : 'equilibre--ko'">
          {{ b.totaux.equilibre ? '✓ Équilibré' : '✗ Déséquilibre détecté' }}
        </div>

        <div class="card">
          @if (loading()) {
            <p class="empty">Chargement…</p>
          } @else if (b.lignes.length === 0) {
            <p class="empty">Aucune écriture analytique sur cette période.</p>
          } @else {
            <table class="table">
              <thead>
              <tr>
                <th>Compte</th>
                <th>Type</th>
                <th>Axe</th>
                <th class="num">Débit cumulé</th>
                <th class="num">Crédit cumulé</th>
                <th class="num">Solde net</th>
                <th class="num">Nb écritures</th>
              </tr>
              </thead>
              <tbody>
                @for (l of b.lignes; track l.compte_id + '-' + (l.axe_id ?? 0)) {
                  <tr>
                    <td>{{ l.compte_code }} — {{ l.compte_nom }}</td>
                    <td><span class="badge" [ngClass]="typeBadge(l.compte_type)">{{ l.compte_type }}</span></td>
                    <td>{{ l.axe_code ?? '—' }}</td>
                    <td class="num">{{ fmt(l.solde_debit_cumul) }}</td>
                    <td class="num">{{ fmt(l.solde_credit_cumul) }}</td>
                    <td class="num" [class.negatif]="l.solde_net < 0">{{ fmt(l.solde_net) }}</td>
                    <td class="num">{{ l.nb_ecritures }}</td>
                  </tr>
                }
              </tbody>
              <tfoot>
              <tr class="total">
                <td colspan="3">Totaux</td>
                <td class="num">{{ fmt(b.totaux.total_debit) }}</td>
                <td class="num">{{ fmt(b.totaux.total_credit) }}</td>
                <td colspan="2"></td>
              </tr>
              </tfoot>
            </table>
          }
        </div>
      }
    }

    <!-- ── Onglet Budget vs Réel ─────────────────────────────────────────── -->
    @if (onglet() === 'budget-reel') {
      @if (exercices().length === 0 && !loading()) {
        <div class="card">
          <p class="empty">
            Aucun exercice comptable créé.
            <a routerLink="/exercices">Créer un exercice</a> pour activer le suivi budgétaire multi-périodes.
          </p>
        </div>
      } @else {
        <div class="card mb-4">
          <div class="filters">
            <div class="form-group">
              <label>Année</label>
              <select class="form-control" [(ngModel)]="filtresBudget.annee">
                @for (e of exercices(); track e.id) {
                  <option [ngValue]="e.annee">{{ e.annee }}</option>
                }
              </select>
            </div>
            <div class="form-group">
              <label>Budget</label>
              <select class="form-control" [(ngModel)]="filtresBudget.budget_id">
                <option [ngValue]="undefined">Budget actif</option>
                @for (b of budgets(); track b.id) {
                  <option [ngValue]="b.id">{{ b.libelle }}</option>
                }
              </select>
            </div>
            <div class="form-group">
              <label>Axe</label>
              <select class="form-control" [(ngModel)]="filtresBudget.axe_id">
                <option [ngValue]="undefined">Tous les axes</option>
                @for (a of axes(); track a.id) {
                  <option [ngValue]="a.id">{{ a.code }} — {{ a.libelle }}</option>
                }
              </select>
            </div>
            <div class="form-group">
              <label>Granularité</label>
              <div class="radio-row">
                <label><input type="radio" name="gran" value="MOIS" [(ngModel)]="filtresBudget.granularite" /> Mensuel</label>
                <label><input type="radio" name="gran" value="TRIMESTRE" [(ngModel)]="filtresBudget.granularite" /> Trimestriel</label>
              </div>
            </div>
            <div class="form-group">
              <label class="checkbox-label">
                <input type="checkbox" [(ngModel)]="filtresBudget.comparerN1" />
                Comparer avec N-1
              </label>
            </div>
            <div class="form-group form-group--actions">
              <button class="btn btn-primary" (click)="chargerBudgetReel()" [disabled]="loading()">
                {{ loading() ? 'Chargement…' : 'Actualiser' }}
              </button>
              <button class="btn btn-secondary" (click)="exporterBudgetReel()" [disabled]="exporting()">Exporter Excel</button>
            </div>
          </div>
        </div>

        @if (budgetReel(); as br) {
          <div class="mb-4">
            <app-chart-wrapper
              title="Prévu vs Réalisé"
              [subtitle]="br.budget_nom ?? 'Aucun budget actif — réalisés uniquement'"
              [options]="chartOptions()" />
          </div>

          <div class="card">
            @if (loading()) {
              <p class="empty">Chargement…</p>
            } @else {
              <table class="table">
                <thead>
                <tr>
                  <th>Période</th>
                  <th class="num">Prévu</th>
                  <th class="num">Réalisé</th>
                  @if (filtresBudget.comparerN1 && evolution()) {
                    <th class="num">Réalisé N-1</th>
                    <th class="num">Variation</th>
                  }
                  <th class="num">Écart</th>
                  <th class="num progress-col">Taux réalisation</th>
                </tr>
                </thead>
                <tbody>
                  @for (p of br.periodes; track p.label; let i = $index) {
                    <tr>
                      <td>{{ p.label }}</td>
                      <td class="num">{{ p.prevu !== null ? fmt(p.prevu) : '—' }}</td>
                      <td class="num">{{ fmt(p.realise) }}</td>
                      @if (filtresBudget.comparerN1 && evolution(); as evo) {
                        <td class="num">{{ fmt(evo.periodes[i].realise_n1) }}</td>
                        <td class="num" [ngClass]="(evo.periodes[i].variation_pct ?? 0) >= 0 ? 'positif' : 'negatif'">
                          {{ evo.periodes[i].variation_pct !== null ? (evo.periodes[i].variation_pct + ' %') : '—' }}
                        </td>
                      }
                      <td class="num" [ngClass]="ecartClass(p.ecart)">
                        {{ p.ecart !== null ? fmt(p.ecart) : '—' }}
                      </td>
                      <td class="num progress-col">
                        @if (p.taux_realisation !== null) {
                          <div class="progress">
                            <div class="progress-bar" [class.progress-bar--over]="p.taux_realisation > 100"
                                 [style.width.%]="taux(p.taux_realisation)"></div>
                          </div>
                          <span class="progress-label">{{ p.taux_realisation }} %</span>
                        } @else { — }
                      </td>
                    </tr>
                  }
                </tbody>
                <tfoot>
                <tr class="total">
                  <td>Cumul {{ br.annee }}</td>
                  <td class="num">{{ br.cumul.prevu !== null ? fmt(br.cumul.prevu) : '—' }}</td>
                  <td class="num">{{ fmt(br.cumul.realise) }}</td>
                  @if (filtresBudget.comparerN1 && evolution()) {
                    <td class="num" colspan="2"></td>
                  }
                  <td class="num" [ngClass]="ecartClass(br.cumul.ecart)">
                    {{ br.cumul.ecart !== null ? fmt(br.cumul.ecart) : '—' }}
                  </td>
                  <td class="num">{{ br.cumul.taux_realisation !== null ? (br.cumul.taux_realisation + ' %') : '—' }}</td>
                </tr>
                </tfoot>
              </table>
            }
          </div>
        }
      }
    }
  `,
  styles: [`
    .page-header { margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: #6b7280; font-size: 0.85rem; }
    .tabs { display: flex; gap: 0.25rem; margin-bottom: 1rem; border-bottom: 2px solid #e5e7eb; }
    .tab { border: none; background: none; padding: 0.6rem 1.1rem; cursor: pointer; font-weight: 600; color: #6b7280; border-bottom: 2px solid transparent; margin-bottom: -2px; }
    .tab--active { color: #2563eb; border-bottom-color: #2563eb; }
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .mb-4 { margin-bottom: 1rem; }
    .filters { display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: flex-end; }
    .form-group label { display: block; margin-bottom: 0.35rem; font-size: 0.8rem; font-weight: 600; }
    .form-control { border: 1px solid #d1d5db; border-radius: 6px; padding: 0.5rem 0.65rem; box-sizing: border-box; min-width: 150px; }
    .radio-row { display: flex; gap: 0.75rem; padding: 0.5rem 0; }
    .radio-row label { display: inline-flex; align-items: center; gap: 0.3rem; margin: 0; font-weight: 400; }
    .checkbox-label { display: inline-flex !important; align-items: center; gap: 0.4rem; padding: 0.5rem 0; font-weight: 400 !important; }
    .form-group--actions { display: flex; gap: 0.5rem; align-items: center; flex-wrap: wrap; }
    .export-split { display: flex; gap: 0.25rem; }
    .kpi-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; margin-bottom: 1rem; }
    .kpi { border-radius: 8px; padding: 0.9rem 1rem; display: flex; flex-direction: column; gap: 0.3rem; background: #f9fafb; }
    .kpi--charges { background: #fef2f2; }
    .kpi--produits { background: #f0fdf4; }
    .kpi-label { font-size: 0.72rem; text-transform: uppercase; color: #6b7280; }
    .kpi-value { font-size: 1.2rem; font-weight: 700; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.6rem; border-bottom: 1px solid #f3f4f6; text-align: left; }
    .table th { font-size: 0.75rem; text-transform: uppercase; color: #6b7280; }
    .num { text-align: right !important; white-space: nowrap; }
    .negatif { color: #dc2626; }
    .badge { padding: 0.2rem 0.55rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--charge { background: #fee2e2; color: #991b1b; }
    .badge--produit { background: #dcfce7; color: #166534; }
    .badge--neutre { background: #f3f4f6; color: #4b5563; }
    .subtotal td { font-weight: 700; background: #f9fafb; }
    .total td { font-weight: 700; background: #eff6ff; border-top: 2px solid #bfdbfe; }
    .equilibre { display: inline-block; margin-bottom: 1rem; padding: 0.45rem 0.9rem; border-radius: 999px; font-weight: 600; font-size: 0.85rem; }
    .equilibre--ok { background: #dcfce7; color: #166534; }
    .equilibre--ko { background: #fee2e2; color: #991b1b; }
    .positif { color: #16a34a; }
    .progress-col { min-width: 140px; }
    .progress { display: inline-block; width: 80px; height: 8px; background: #e5e7eb; border-radius: 999px; overflow: hidden; vertical-align: middle; margin-right: 0.4rem; }
    .progress-bar { height: 100%; background: #2563eb; border-radius: 999px; }
    .progress-bar--over { background: #dc2626; }
    .progress-label { font-size: 0.78rem; color: #4b5563; }
    .empty { color: #6b7280; text-align: center; margin: 0.75rem 0; }
    .btn { border: none; border-radius: 6px; padding: 0.5rem 1rem; cursor: pointer; font-weight: 500; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: #2563eb; color: white; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #fee2e2; border-left: 4px solid #ef4444; color: #991b1b; border-radius: 4px; }
    @media (max-width: 900px) {
      .kpi-row { grid-template-columns: 1fr; }
      .card { overflow-x: auto; }
      .table { min-width: 768px; }
    }
  `],
})
export class RapportsAnalytiquesPage implements OnInit {
  private api = inject(ApiService);

  onglet = signal<Onglet>('pnl');
  axes = signal<AxeAnalytique[]>([]);
  pnl = signal<PnlAnalytiqueResponse | null>(null);
  balance = signal<BalanceAnalytiqueResponse | null>(null);
  exercices = signal<ExerciceComptable[]>([]);
  budgets = signal<Budget[]>([]);
  budgetReel = signal<BudgetReelResponse | null>(null);
  evolution = signal<EvolutionNn1Response | null>(null);
  loading = signal(false);
  exporting = signal(false);
  error = signal('');

  filtresBudget: {
    annee: number;
    budget_id?: number;
    axe_id?: number;
    granularite: 'MOIS' | 'TRIMESTRE';
    comparerN1: boolean;
  } = {
    annee: new Date().getFullYear(),
    budget_id: undefined,
    axe_id: undefined,
    granularite: 'MOIS',
    comparerN1: false,
  };

  chartOptions = computed(() => {
    const br = this.budgetReel();
    if (!br) return null;
    const labels = br.periodes.map(p => p.label);
    const prevu = br.periodes.map(p => p.prevu !== null ? Number(p.prevu) : 0);
    const realise = br.periodes.map(p => Number(p.realise));
    return {
      tooltip: { trigger: 'axis' },
      legend: { data: ['Prévu', 'Réalisé'] },
      grid: { left: 60, right: 20, top: 40, bottom: 60 },
      xAxis: { type: 'category', data: labels, axisLabel: { rotate: 35 } },
      yAxis: { type: 'value' },
      series: [
        { name: 'Prévu', type: 'bar', data: prevu, itemStyle: { color: '#2563eb' } },
        {
          name: 'Réalisé', type: 'bar',
          data: br.periodes.map(p => ({
            value: Number(p.realise),
            itemStyle: { color: (p.ecart ?? 0) > 0 ? '#dc2626' : '#16a34a' },
          })),
        },
      ],
    };
  });

  filtres: {
    date_debut: string;
    date_fin: string;
    axe_id?: number;
    groupe_par: 'AXE' | 'COMPTE';
    compte_type?: string;
    avec_solde_nul: boolean;
  };

  groupesPnl = computed<GroupePnl[]>(() => {
    const lignes = this.pnl()?.lignes ?? [];
    const groupes = new Map<string, GroupePnl>();
    for (const l of lignes) {
      const key = l.axe_code ?? '—';
      if (!groupes.has(key)) {
        groupes.set(key, { axeLabel: key, lignes: [], charges: 0, produits: 0, solde: 0 });
      }
      const g = groupes.get(key)!;
      g.lignes.push(l);
      g.charges += Number(l.charges);
      g.produits += Number(l.produits);
      g.solde += Number(l.solde);
    }
    return [...groupes.values()];
  });

  constructor() {
    const now = new Date();
    const premierDuMois = new Date(now.getFullYear(), now.getMonth(), 1);
    this.filtres = {
      date_debut: premierDuMois.toISOString().slice(0, 10),
      date_fin: now.toISOString().slice(0, 10),
      axe_id: undefined,
      groupe_par: 'AXE',
      compte_type: undefined,
      avec_solde_nul: false,
    };
  }

  ngOnInit(): void {
    this.api.getAxes().subscribe({ next: (a) => this.axes.set(a), error: () => {} });
    this.chargerPnl();
  }

  private periodeIso(): { date_debut: string; date_fin: string } {
    return {
      date_debut: new Date(this.filtres.date_debut).toISOString(),
      date_fin: new Date(`${this.filtres.date_fin}T23:59:59`).toISOString(),
    };
  }

  private readonly euros = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });

  fmt(montant: number | null | undefined): string {
    return this.euros.format(Number(montant ?? 0));
  }

  typeBadge(type: string): string {
    switch (type) {
      case 'CHARGE': return 'badge--charge';
      case 'PRODUIT': return 'badge--produit';
      default: return 'badge--neutre';
    }
  }

  chargerPnl(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getPnlAnalytique({
      ...this.periodeIso(),
      axe_id: this.filtres.axe_id,
      groupe_par: this.filtres.groupe_par,
    }).subscribe({
      next: (res) => {
        this.pnl.set(res.data);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger le P&L analytique.'));
        this.loading.set(false);
      },
    });
  }

  chargerBalance(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getBalanceAnalytique({
      ...this.periodeIso(),
      axe_id: this.filtres.axe_id,
      compte_type: this.filtres.compte_type,
      avec_solde_nul: this.filtres.avec_solde_nul,
    }).subscribe({
      next: (res) => {
        this.balance.set(res.data);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger la balance analytique.'));
        this.loading.set(false);
      },
    });
  }

  private telecharger(blob: Blob, prefix: string, format: ExportFormat): void {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `syscora-${prefix}-${new Date().toISOString().slice(0, 10)}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  exporterPnl(format: ExportFormat): void {
    this.exporting.set(true);
    this.api.exportPnlAnalytique({ ...this.periodeIso(), axe_id: this.filtres.axe_id, format }).subscribe({
      next: (blob) => {
        this.telecharger(blob, 'pnl', format);
        this.exporting.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Export impossible.'));
        this.exporting.set(false);
      },
    });
  }

  activerBudgetReel(): void {
    this.onglet.set('budget-reel');
    if (this.exercices().length === 0) {
      this.api.getExercices().subscribe({
        next: (res) => {
          const exos = [...res.data].sort((a, b) => b.annee - a.annee);
          this.exercices.set(exos);
          if (exos.length > 0) {
            if (!exos.some(e => e.annee === this.filtresBudget.annee)) {
              this.filtresBudget.annee = exos[0].annee;
            }
            this.chargerBudgetReel();
          }
        },
        error: () => {},
      });
    }
  }

  chargerBudgetReel(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.getBudgets(this.filtresBudget.annee).subscribe({
      next: (res) => this.budgets.set(res.data),
      error: () => {},
    });
    this.api.getBudgetReelMultiPeriodes({
      annee: this.filtresBudget.annee,
      budget_id: this.filtresBudget.budget_id,
      axe_id: this.filtresBudget.axe_id,
      granularite: this.filtresBudget.granularite,
    }).subscribe({
      next: (res) => {
        this.budgetReel.set(res.data);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger le budget vs réel.'));
        this.loading.set(false);
      },
    });
    if (this.filtresBudget.comparerN1) {
      this.api.getEvolutionNvsN1({
        annee: this.filtresBudget.annee,
        axe_id: this.filtresBudget.axe_id,
        granularite: this.filtresBudget.granularite,
      }).subscribe({
        next: (res) => this.evolution.set(res.data),
        error: () => this.evolution.set(null),
      });
    } else {
      this.evolution.set(null);
    }
  }

  exporterBudgetReel(): void {
    this.exporting.set(true);
    this.api.exportBudgetReel({
      annee: this.filtresBudget.annee,
      budget_id: this.filtresBudget.budget_id,
      axe_id: this.filtresBudget.axe_id,
      granularite: this.filtresBudget.granularite,
    }).subscribe({
      next: (blob) => {
        this.telecharger(blob, 'budget-reel', 'xlsx');
        this.exporting.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Export impossible.'));
        this.exporting.set(false);
      },
    });
  }

  ecartClass(ecart: number | null): string {
    if (ecart === null) return '';
    return ecart > 0 ? 'negatif' : 'positif';
  }

  taux(t: number): number {
    return Math.min(Math.max(t, 0), 100);
  }

  exporterBalance(format: ExportFormat): void {
    this.exporting.set(true);
    this.api.exportBalanceAnalytique({ ...this.periodeIso(), axe_id: this.filtres.axe_id, format }).subscribe({
      next: (blob) => {
        this.telecharger(blob, 'balance', format);
        this.exporting.set(false);
      },
      error: (err) => {
        this.error.set(getApiErrorMessage(err, 'Export impossible.'));
        this.exporting.set(false);
      },
    });
  }
}
