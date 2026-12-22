import { Component, Input, OnChanges, SimpleChanges, computed, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ElementsARapprocher, TresorerieApiService } from '../../services/api/tresorerie-api.service';
import { AuthService } from '../../services/auth.service';
import { CompteBancaire, RapprochementAutoResponse, RapprochementSuggestion } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-rapprochement-panel',
  standalone: true,
  imports: [FormsModule, DecimalPipe],
  template: `
    @if (!compte) {
      <div class="card empty-card"><p>Sélectionnez un compte bancaire.</p></div>
    } @else {
      <div class="card mb-4">
        <div class="panel-header">
          <h2>Rapprochement — {{ compte.libelle }}</h2>
          @if (canWrite()) {
            <div class="actions">
              <button class="btn btn-secondary btn-sm" (click)="loadSuggestions()" [disabled]="loading()">Suggestions</button>
              <button class="btn btn-secondary btn-sm" (click)="runDryRun()" [disabled]="loading() || !canWrite()">Preview (dry run)</button>
              <button class="btn btn-primary btn-sm" (click)="runExecute()" [disabled]="loading() || !canWrite()">Exécuter auto</button>
            </div>
          }
        </div>

        @if (error()) { <div class="alert-error">{{ error() }}</div> }
        @if (message()) { <div class="alert-success">{{ message() }}</div> }

        @if (dryRunResult()) {
          <div class="dry-run-summary">
            <strong>Simulation :</strong> {{ dryRunResult()!.matched }} rapprochement(s), {{ dryRunResult()!.skipped }} ignoré(s)
          </div>
        }

        @if (loading()) { <p class="empty-row">Chargement…</p> }
        @else if (suggestions().length === 0 && !dryRunResult()) {
          <p class="empty-row">Aucune suggestion. Cliquez sur « Suggestions ».</p>
        } @else if (suggestions().length) {
          <p class="meta">{{ unmatchedTx() }} transaction(s) sans match · {{ unmatchedLg() }} ligne(s) GL sans match</p>
          <table class="data-table">
            <thead>
              <tr><th>Tx ID</th><th>Ligne GL</th><th>Score</th><th>Critères</th><th></th></tr>
            </thead>
            <tbody>
              @for (s of suggestions(); track s.transaction_id + '-' + s.ligne_ecriture_id) {
                <tr>
                  <td class="mono">#{{ s.transaction_id }}</td>
                  <td class="mono">#{{ s.ligne_ecriture_id }}</td>
                  <td><span class="badge badge--score">{{ s.score | number:'1.0-0' }}%</span></td>
                  <td>{{ s.criteres.join(', ') }}</td>
                  <td>
                    @if (canWrite()) {
                      <button class="btn btn-secondary btn-sm" (click)="reconcilierManuel(s)">Valider</button>
                      <button class="btn btn-secondary btn-sm" (click)="reconcilierForce(s)">Forcer</button>
                    }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        }
      </div>

      @if (canWrite()) {
        <div class="card">
          <h3 class="card-title">Rapprochement manuel</h3>
          <div class="form-row">
            <div class="form-group">
              <label>Transaction du relevé</label>
              <select class="form-control" [(ngModel)]="manualTxId">
                <option [ngValue]="0">— Choisir ({{ elements().transactions.length }}) —</option>
                @for (t of elements().transactions; track t.id) {
                  <option [ngValue]="t.id">{{ t.date }} · {{ t.sens }} {{ t.montant | number:'1.0-2' }} · {{ t.libelle }}</option>
                }
              </select>
            </div>
            <div class="form-group">
              <label>Ligne du grand livre</label>
              <select class="form-control" [(ngModel)]="manualLigneId">
                <option [ngValue]="0">— Choisir ({{ elements().lignes.length }}) —</option>
                @for (l of elements().lignes; track l.id) {
                  <option [ngValue]="l.id">{{ l.date }} · {{ (+l.debit || +l.credit) | number:'1.0-2' }} · {{ l.libelle }}</option>
                }
              </select>
            </div>
          </div>
          <button class="btn btn-primary" (click)="reconcilierManuelIds(false)" [disabled]="loading() || !manualTxId || !manualLigneId">Rapprocher</button>
          <button class="btn btn-secondary" (click)="reconcilierManuelIds(true)" [disabled]="loading() || !manualTxId || !manualLigneId">Forcer montant</button>
        </div>
      }
    }
  `,
  styles: [`
    .card { background: var(--surface-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .mb-4 { margin-bottom: 1rem; }
    .panel-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; flex-wrap: wrap; }
    .panel-header h2 { margin: 0; font-size: 1.1rem; }
    .actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .badge { padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--score { background: var(--primary-bg); color: var(--primary-dark); }
    .meta { font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 0.75rem; }
    .empty, .empty-card { text-align: center; color: var(--text-secondary); padding: 1rem; }
    .dry-run-summary { margin-top: 0.75rem; padding: 0.75rem; background: var(--primary-bg); border-radius: 4px; font-size: 0.875rem; }
    .form-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr)); gap: 1rem; }
    .form-group { margin-bottom: 1rem; }
    .form-group label { display: block; font-size: 0.875rem; margin-bottom: 0.25rem; }
    .form-control { min-width: 0; width: 100%; padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px; box-sizing: border-box; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem; margin-right: 0.5rem; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-sm { padding: 0.35rem 0.65rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert-error { padding: 0.75rem; background: var(--danger-bg); color: var(--danger); border-radius: 4px; margin-bottom: 0.75rem; }
    .alert-success { padding: 0.75rem; background: var(--success-bg); color: var(--success); border-radius: 4px; margin-bottom: 0.75rem; }
    .card-title { font-size: 1rem; font-weight: 600; margin: 0 0 1rem; }
  `],
})
export class RapprochementPanelComponent implements OnChanges {
  @Input({ required: true }) compte: CompteBancaire | null = null;

  private tresorerieApi = inject(TresorerieApiService);
  private auth = inject(AuthService);

  suggestions = signal<RapprochementSuggestion[]>([]);
  unmatchedTx = signal(0);
  unmatchedLg = signal(0);
  dryRunResult = signal<RapprochementAutoResponse | null>(null);
  loading = signal(false);
  error = signal('');
  message = signal('');
  manualTxId = 0;
  manualLigneId = 0;
  elements = signal<ElementsARapprocher>({ transactions: [], lignes: [] });

  canWrite = computed(() => this.auth.user()?.permissions?.includes('tresorerie.write') ?? false);

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['compte']) {
      this.suggestions.set([]);
      this.dryRunResult.set(null);
      this.error.set('');
      this.message.set('');
      this.loadElements();
    }
  }

  private loadElements(): void {
    this.manualTxId = 0;
    this.manualLigneId = 0;
    this.elements.set({ transactions: [], lignes: [] });
    if (!this.compte) return;
    this.tresorerieApi.getElementsARapprocher(this.compte.id).subscribe({ next: (e) => this.elements.set(e), error: () => {} });
  }

  loadSuggestions(): void {
    if (!this.compte) return;
    this.loading.set(true);
    this.error.set('');
    this.tresorerieApi.getRapprochementSuggestions(this.compte.id).subscribe({
      next: (data) => {
        this.suggestions.set(data.suggestions);
        this.unmatchedTx.set(data.unmatched_transactions);
        this.unmatchedLg.set(data.unmatched_lignes);
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les suggestions.'));
        this.loading.set(false);
      },
    });
  }

  runDryRun(): void {
    this.runAuto(true);
  }

  runExecute(): void {
    if (!confirm('Exécuter le rapprochement automatique ?')) return;
    this.runAuto(false);
  }

  private runAuto(dryRun: boolean): void {
    if (!this.compte) return;
    this.loading.set(true);
    this.error.set('');
    this.tresorerieApi.runRapprochementAuto(this.compte.id, { score_min: 90, dry_run: dryRun }).subscribe({
      next: (data) => {
        this.dryRunResult.set(data);
        this.message.set(`${data.matched} rapprochement(s)${dryRun ? ' (simulation)' : ''}`);
        this.loading.set(false);
        if (!dryRun) { this.loadSuggestions(); this.loadElements(); }
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Rapprochement auto impossible.'));
        this.loading.set(false);
      },
    });
  }

  reconcilierManuel(s: RapprochementSuggestion): void {
    this.reconcilier(s.transaction_id, s.ligne_ecriture_id, false);
  }

  reconcilierForce(s: RapprochementSuggestion): void {
    this.reconcilier(s.transaction_id, s.ligne_ecriture_id, true);
  }

  reconcilierManuelIds(force: boolean): void {
    if (!this.manualTxId || !this.manualLigneId) return;
    this.reconcilier(this.manualTxId, this.manualLigneId, force);
  }

  private reconcilier(txId: number, ligneId: number, force: boolean): void {
    this.loading.set(true);
    this.error.set('');
    this.tresorerieApi.reconcilierTransaction(txId, ligneId, force).subscribe({
      next: () => {
        this.message.set('Transaction rapprochée.');
        this.loadElements();
        this.loading.set(false);
        this.loadSuggestions();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Rapprochement manuel impossible.'));
        this.loading.set(false);
      },
    });
  }
}
