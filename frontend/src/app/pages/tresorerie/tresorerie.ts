import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { DatePipe, NgClass } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { TresorerieApiService } from '../../services/api/tresorerie-api.service';
import { AuthService } from '../../services/auth.service';
import { RapprochementPanelComponent } from './rapprochement-panel';
import {
  CompteBancaire,
  CompteGeneral,
  ImportBancaireResult,
  TransactionBancaire,
} from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

type ReconcileFilter = '' | 'true' | 'false';
type ImportFormat = 'csv' | 'ofx' | 'mt940';
type TresorerieTab = 'releves' | 'rapprochement';

@Component({
  selector: 'app-tresorerie',
  standalone: true,
  imports: [MontantPipe, ReactiveFormsModule, DatePipe, NgClass, RapprochementPanelComponent],
  template: `
    <div class="page-header">
      <div>
        <h1>Trésorerie</h1>
        <p class="subtitle">Comptes bancaires, relevés et transactions</p>
      </div>
      @if (canWrite()) {
        <button class="btn btn-primary" (click)="toggleForm()">
          {{ showForm() ? 'Annuler' : '+ Compte bancaire' }}
        </button>
      }
    </div>

    @if (showForm() && canWrite()) {
      <div class="card mb-4">
        <h2 class="card-title">Nouveau compte bancaire</h2>
        <form [formGroup]="form" (ngSubmit)="submitCompte()">
          <div class="form-row">
            <div class="form-group">
              <label>Code</label>
              <input type="text" formControlName="code" class="form-control" placeholder="BNQ-001" />
            </div>
            <div class="form-group">
              <label>Libellé</label>
              <input type="text" formControlName="libelle" class="form-control" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>IBAN</label>
              <input type="text" formControlName="iban" class="form-control" />
            </div>
            <div class="form-group">
              <label>BIC</label>
              <input type="text" formControlName="bic" class="form-control" />
            </div>
          </div>
          <div class="form-group">
            <label>Compte GL (classe 5 — banque)</label>
            <select formControlName="compte_gl_id" class="form-control">
              <option [ngValue]="null" disabled>Sélectionner un compte…</option>
              @for (cg of comptesGl(); track cg.id) {
                <option [ngValue]="cg.id">{{ cg.numero }} — {{ cg.libelle }}</option>
              }
            </select>
          </div>
          @if (formError()) { <div class="alert-error">{{ formError() }}</div> }
          <button type="submit" class="btn btn-primary" [disabled]="form.invalid || submitting()">
            {{ submitting() ? 'Création…' : 'Créer le compte' }}
          </button>
        </form>
      </div>
    }

    @if (error()) {
      <div class="alert-error" role="alert">{{ error() }}</div>
    }

    <div class="layout">
      <div class="comptes-list">
        <div class="card">
          <h2 class="card-title">Comptes bancaires</h2>
          @if (loadingComptes()) {
            <p class="empty-row">Chargement…</p>
          } @else if (comptes().length === 0) {
            <p class="empty-row">Aucun compte bancaire.</p>
          } @else {
            @for (c of comptes(); track c.id) {
              <div
                class="compte-item"
                [class.compte-item--selected]="selectedCompte()?.id === c.id"
                (click)="selectCompte(c)"
              >
                <span class="compte-item__code">{{ c.code }}</span>
                <span class="compte-item__libelle">{{ c.libelle }}</span>
                @if (c.compte_gl) {
                  <span class="compte-item__gl mono">{{ c.compte_gl.numero }}</span>
                }
              </div>
            }
          }
        </div>
      </div>

      <div class="detail-panel">
        @if (selectedCompte()) {
          <div class="card mb-4">
            <div class="panel-header">
              <div>
                <h2>{{ selectedCompte()!.libelle }}</h2>
                <p class="subtitle">{{ selectedCompte()!.code }}
                  @if (selectedCompte()!.iban) { · {{ selectedCompte()!.iban }} }
                </p>
              </div>
              @if (canWrite()) {
                <div class="import-actions">
                  <label class="btn btn-secondary btn-sm import-btn">
                    CSV
                    <input type="file" accept=".csv" hidden (change)="onImport($event, 'csv')" />
                  </label>
                  <label class="btn btn-secondary btn-sm import-btn">
                    OFX
                    <input type="file" accept=".ofx" hidden (change)="onImport($event, 'ofx')" />
                  </label>
                  <label class="btn btn-secondary btn-sm import-btn">
                    MT940
                    <input type="file" accept=".940,.sta,.txt" hidden (change)="onImport($event, 'mt940')" />
                  </label>
                </div>
              }
            </div>

            @if (importing()) {
              <p class="import-status">Import en cours…</p>
            }

            @if (importResult()) {
              <div class="import-summary" [class.import-summary--ok]="importResult()!.errors.length === 0">
                <strong>Import {{ lastImportFormat()?.toUpperCase() }} terminé</strong>
                <span>{{ importResult()!.imported }} importée(s)</span>
                <span>{{ importResult()!.skipped }} doublon(s) ignoré(s)</span>
                @if (importResult()!.errors.length) {
                  <ul class="import-errors">
                    @for (e of importResult()!.errors; track e) {
                      <li>{{ e }}</li>
                    }
                  </ul>
                }
              </div>
            }
          </div>

          <div class="tabs">
            <button class="tab-btn" [class.tab-btn--active]="activeTab() === 'releves'" (click)="activeTab.set('releves')">
              Relevés
            </button>
            <button class="tab-btn" [class.tab-btn--active]="activeTab() === 'rapprochement'" (click)="activeTab.set('rapprochement')">
              Rapprochement
            </button>
          </div>

          @if (activeTab() === 'releves') {
            <div class="filters-bar">
              <select class="form-control" [value]="reconcileFilter()" (change)="onReconcileFilter($event)">
                <option value="">Toutes les transactions</option>
                <option value="false">Non rapprochées</option>
                <option value="true">Rapprochées</option>
              </select>
            </div>

            <div class="card">
              @if (loadingTx()) {
                <p class="empty-row">Chargement des transactions…</p>
              } @else if (transactions().length === 0) {
                <p class="empty-row">Aucune transaction pour ce compte.</p>
              } @else {
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Libellé</th>
                      <th>Réf.</th>
                      <th class="text-right">Montant</th>
                      <th>Sens</th>
                      <th>Statut</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (tx of transactions(); track tx.id) {
                      <tr>
                        <td class="nowrap">{{ tx.date_operation | date:'dd/MM/yyyy' }}</td>
                        <td>{{ tx.libelle }}</td>
                        <td class="mono">{{ tx.reference_banque || '—' }}</td>
                        <td class="text-right mono">{{ tx.montant | montant }}</td>
                        <td>
                          <span class="badge" [ngClass]="tx.sens === 'DEBIT' ? 'badge--debit' : 'badge--credit'">
                            {{ tx.sens }}
                          </span>
                        </td>
                        <td>
                          <span class="badge" [class.badge--ok]="tx.is_reconciled" [class.badge--pending]="!tx.is_reconciled">
                            {{ tx.is_reconciled ? 'Rapprochée' : 'En attente' }}
                          </span>
                        </td>
                      </tr>
                    }
                  </tbody>
                </table>
                <div class="pagination">
                  <button class="btn btn-secondary" [disabled]="txSkip() === 0" (click)="prevTxPage()">← Précédent</button>
                  <span>{{ txTotal() }} transaction(s)</span>
                  <button class="btn btn-secondary" [disabled]="txSkip() + transactions().length >= txTotal()" (click)="nextTxPage()">Suivant →</button>
                </div>
              }
            </div>
          } @else {
            <app-rapprochement-panel [compte]="selectedCompte()" />
          }
        } @else {
          <div class="card empty-card">
            <p>Sélectionnez un compte bancaire pour voir les transactions et importer un relevé.</p>
          </div>
        }
      </div>
    </div>
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .subtitle { margin: 0.25rem 0 0; font-size: 0.85rem; color: var(--text-secondary); }
    .layout { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 1rem; min-width: 0; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); min-width: 0; }
    .card-title { font-size: 1rem; font-weight: 600; margin: 0 0 1rem; }
    .mb-4 { margin-bottom: 1rem; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-group { margin-bottom: 1rem; }
    .form-group label { display: block; font-size: 0.875rem; font-weight: 500; margin-bottom: 0.25rem; }
    .form-control { width: 100%; padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px; font-size: 0.875rem; box-sizing: border-box; }
    .compte-item { padding: 0.75rem; border-radius: 4px; cursor: pointer; margin-bottom: 0.5rem; border: 2px solid transparent; }
    .compte-item:hover { background: var(--bg-hover); }
    .compte-item--selected { border-color: var(--primary); background: var(--primary-bg); }
    .compte-item__code { display: block; font-weight: 600; font-size: 0.875rem; }
    .compte-item__libelle { display: block; font-size: 0.8rem; color: var(--text-primary); margin-top: 0.15rem; }
    .compte-item__gl { display: block; font-size: 0.72rem; color: var(--text-secondary); margin-top: 0.25rem; }
    .panel-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; flex-wrap: wrap; }
    .panel-header h2 { margin: 0; font-size: 1.1rem; font-weight: 700; }
    .import-actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .import-btn { cursor: pointer; margin: 0; }
    .import-status { margin: 0.75rem 0 0; color: var(--text-secondary); font-size: 0.875rem; }
    .import-summary { margin-top: 1rem; padding: 0.75rem 1rem; border-radius: 4px; background: var(--success-bg); border: 1px solid var(--success-bg); font-size: 0.875rem; display: flex; flex-direction: column; gap: 0.25rem; }
    .import-summary--ok { background: var(--success-bg); border-color: var(--success-bg); }
    .import-summary:not(.import-summary--ok) { background: var(--primary-bg); border-color: var(--primary); }
    .import-errors { margin: 0.5rem 0 0; padding-left: 1.25rem; color: var(--primary-dark); }
    .filters-bar { margin-bottom: 1rem; max-width: 280px; }
    .tabs { display: flex; gap: 0.5rem; margin-bottom: 0.75rem; }
    .tab-btn { border: 1px solid var(--border-color); background: var(--bg-card); color: var(--text-primary); border-radius: 4px; padding: 0.4rem 0.75rem; cursor: pointer; font-size: 0.82rem; }
    .tab-btn--active { background: #e0e7ff; color: #3730a3; border-color: #c7d2fe; font-weight: 600; }
    .text-right { text-align: right; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .nowrap { white-space: nowrap; }
    .badge { padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--debit { background: var(--danger-bg); color: var(--danger); }
    .badge--credit { background: var(--success-bg); color: var(--success); }
    .badge--ok { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--pending { background: var(--neutral-bg); color: var(--text-secondary); }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .empty, .empty-card { text-align: center; color: var(--text-secondary); font-size: 0.875rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-sm { padding: 0.35rem 0.65rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger); border-radius: 4px; color: var(--danger); font-size: 0.875rem; }

    @media (max-width: 900px) {
      .layout { grid-template-columns: 1fr; }
      .form-row { grid-template-columns: 1fr; }
      .page-header { flex-direction: column; align-items: stretch; }
      .card { padding: 1rem; overflow-x: auto; }
      .data-table { min-width: 640px; }
    }
  `],
})
export class TresoreriePage implements OnInit {
  private comptaApi = inject(ComptaApiService);
  private tresorerieApi = inject(TresorerieApiService);
  private auth = inject(AuthService);
  private fb = inject(FormBuilder);

  comptes = signal<CompteBancaire[]>([]);
  comptesGl = signal<CompteGeneral[]>([]);
  selectedCompte = signal<CompteBancaire | null>(null);
  transactions = signal<TransactionBancaire[]>([]);
  txTotal = signal(0);
  txSkip = signal(0);
  reconcileFilter = signal<ReconcileFilter>('');
  loadingComptes = signal(false);
  loadingTx = signal(false);
  showForm = signal(false);
  submitting = signal(false);
  importing = signal(false);
  formError = signal('');
  error = signal('');
  importResult = signal<ImportBancaireResult | null>(null);
  lastImportFormat = signal<ImportFormat | null>(null);
  activeTab = signal<TresorerieTab>('releves');

  readonly txLimit = 50;
  canWrite = computed(() => this.auth.user()?.permissions?.includes('tresorerie.write') ?? false);

  form = this.fb.group({
    code: ['', Validators.required],
    libelle: ['', Validators.required],
    iban: [''],
    bic: [''],
    compte_gl_id: [null as number | null, Validators.required],
  });

  ngOnInit(): void {
    this.loadComptes(true);
    this.comptaApi.getComptesGeneraux({ prefixe: '5', limit: 200 }).subscribe({
      next: (r: any) => this.comptesGl.set(r.data.filter((c: any) => c.numero.startsWith('5'))),
      error: () => {},
    });
  }

  loadComptes(selectFirst = false): void {
    this.loadingComptes.set(true);
    this.error.set('');
    this.tresorerieApi.getComptesBancaires().subscribe({
      next: (data) => {
        this.comptes.set(data);
        this.loadingComptes.set(false);
        if (selectFirst && data.length && !this.selectedCompte()) {
          this.selectCompte(data[0]);
        } else if (this.selectedCompte()) {
          const updated = data.find(c => c.id === this.selectedCompte()!.id);
          if (updated) this.selectedCompte.set(updated);
        }
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les comptes bancaires.'));
        this.loadingComptes.set(false);
      },
    });
  }

  selectCompte(compte: CompteBancaire): void {
    this.selectedCompte.set(compte);
    this.activeTab.set('releves');
    this.txSkip.set(0);
    this.importResult.set(null);
    this.loadTransactions();
  }

  loadTransactions(): void {
    const compte = this.selectedCompte();
    if (!compte) return;

    this.loadingTx.set(true);
    const filter = this.reconcileFilter();
    const isReconciled = filter === '' ? undefined : filter === 'true';

    this.tresorerieApi.getTransactionsBancaires(compte.id, this.txSkip(), this.txLimit, isReconciled).subscribe({
      next: (r: any) => {
        this.transactions.set(r.data);
        this.txTotal.set(r.meta.total);
        this.loadingTx.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les transactions.'));
        this.loadingTx.set(false);
      },
    });
  }

  toggleForm(): void {
    this.showForm.update(v => !v);
    this.formError.set('');
    if (!this.showForm()) this.form.reset();
  }

  submitCompte(): void {
    if (this.form.invalid) return;
    this.submitting.set(true);
    this.formError.set('');
    const v = this.form.getRawValue();
    this.tresorerieApi.createCompteBancaire({
      code: v.code!,
      libelle: v.libelle!,
      iban: v.iban || undefined,
      bic: v.bic || undefined,
      compte_gl_id: v.compte_gl_id!,
    }).subscribe({
      next: (created: any) => {
        this.submitting.set(false);
        this.showForm.set(false);
        this.form.reset();
        this.loadComptes();
        this.selectCompte(created);
      },
      error: (err: any) => {
        this.formError.set(getApiErrorMessage(err, 'Création impossible.'));
        this.submitting.set(false);
      },
    });
  }

  onReconcileFilter(e: Event): void {
    this.reconcileFilter.set((e.target as HTMLSelectElement).value as ReconcileFilter);
    this.txSkip.set(0);
    this.loadTransactions();
  }

  prevTxPage(): void {
    this.txSkip.update(s => Math.max(0, s - this.txLimit));
    this.loadTransactions();
  }

  nextTxPage(): void {
    this.txSkip.update(s => s + this.txLimit);
    this.loadTransactions();
  }

  onImport(e: Event, format: ImportFormat): void {
    const input = e.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    const compte = this.selectedCompte();
    if (!file || !compte) return;

    this.importing.set(true);
    this.importResult.set(null);
    this.lastImportFormat.set(format);
    this.error.set('');

    this.tresorerieApi.importReleveBancaire(compte.id, format, file).subscribe({
      next: (res: any) => {
        this.importResult.set(res.data);
        this.importing.set(false);
        this.txSkip.set(0);
        this.loadTransactions();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Import impossible.'));
        this.importing.set(false);
      },
    });
  }
}
