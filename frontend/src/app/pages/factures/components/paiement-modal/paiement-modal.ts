import { Component, DestroyRef, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { MontantPipe } from '../../../../shared/devise/montant.pipe';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { DatePipe, DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { FacturationApiService } from '../../../../services/api/facturation-api.service';
import { CompteBancaire, Facture, Paiement } from '../../../../models';
import { getApiErrorMessage } from '../../../../utils/api-error';

@Component({
  selector: 'app-paiement-modal',
  standalone: true,
  imports: [MontantPipe, DatePipe, FormsModule],
  template: `
    <div class="modal-backdrop" (click)="close.emit()"></div>
    <div class="modal">
      <div class="modal-header">
        <h2>Paiements — {{ facture.numero }}</h2>
        <button class="modal-close" (click)="close.emit()">✕</button>
      </div>
      <div class="modal-body">
        @if (error()) {
          <div class="alert-error">{{ error() }}</div>
        }
        <div class="form-row">
          <div class="form-group">
            <label>Montant</label>
            <input type="number" class="form-control" min="0" step="0.01" [(ngModel)]="paiementForm.montant" />
          </div>
          <div class="form-group">
            <label>Date paiement</label>
            <input type="datetime-local" class="form-control" [(ngModel)]="paiementForm.date_paiement" />
          </div>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>Mode</label>
            <select class="form-control" [(ngModel)]="paiementForm.mode">
              <option value="VIREMENT">Virement</option>
              <option value="CHEQUE">Chèque</option>
              <option value="CB">Carte</option>
              <option value="ESPECES">Espèces</option>
            </select>
          </div>
          <div class="form-group">
            <label>Compte bancaire</label>
            <select class="form-control" [(ngModel)]="paiementForm.compte_bancaire_id">
              @for (c of comptesBancaires; track c.id) {
                <option [ngValue]="c.id">{{ c.code }} — {{ c.libelle }}</option>
              }
            </select>
          </div>
          <div class="form-group">
            <label>Référence</label>
            <input class="form-control" [(ngModel)]="paiementForm.reference" />
          </div>
        </div>
        <button class="btn btn-primary btn-sm" (click)="createPaiement()"
                [disabled]="saving() || facture.statut !== 'EMISE'">
          {{ saving() ? 'Enregistrement…' : 'Enregistrer paiement' }}
        </button>

        <h3 class="section-title">Paiements enregistrés</h3>
        @if (paiements().length === 0) {
          <p class="empty-row">Aucun paiement.</p>
        } @else {
          <table class="data-table">
            <thead>
              <tr><th>Date</th><th>Mode</th><th class="text-right">Montant</th><th>Réf.</th><th></th></tr>
            </thead>
            <tbody>
              @for (p of paiements(); track p.id) {
                <tr>
                  <td>{{ p.date_paiement | date:'dd/MM/yyyy HH:mm' }}</td>
                  <td>{{ p.mode }}</td>
                  <td class="text-right">{{ p.montant | montant }}</td>
                  <td>{{ p.reference || '—' }}</td>
                  <td><button class="btn btn-secondary btn-sm" (click)="cancelPaiement(p)" [disabled]="saving()">Annuler</button></td>
                </tr>
              }
            </tbody>
          </table>
        }
      </div>
    </div>
  `,
  styles: [`
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
             background: var(--bg-card); border-radius: 4px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
             width: min(920px, 96vw); max-height: 92vh; display: flex; flex-direction: column;
             z-index: 101; animation: slideIn .2s; }
    @keyframes slideIn { from { transform: translate(-50%,-48%); opacity: 0; } to { transform: translate(-50%,-50%); opacity: 1; } }
    .modal-header { display: flex; justify-content: space-between; align-items: center;
                    padding: 1.25rem 1.5rem; border-bottom: 1px solid var(--neutral-bg); }
    .modal-header h2 { margin: 0; font-size: 1.15rem; font-weight: 700; }
    .modal-close { background: none; border: none; font-size: 1.2rem; cursor: pointer; color: var(--text-tertiary);
                   padding: 0.25rem; border-radius: 4px; }
    .modal-close:hover { color: var(--text-primary); background: var(--neutral-bg); }
    .modal-body { padding: 1.5rem; overflow-y: auto; flex: 1; }
    .form-row { display: flex; gap: 1rem; margin-bottom: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.4rem; flex: 1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; color: var(--text-primary); }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px;
                    font-size: 0.875rem; width: 100%; box-sizing: border-box; }
    .text-right { text-align: right !important; }
    .section-title { font-size: 0.875rem; font-weight: 700; margin: 1.25rem 0 0.5rem; color: var(--text-primary); }
    .alert-error { padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger);
                   border-radius: 4px; font-size: 0.875rem; color: var(--danger); margin-bottom: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer;
           font-size: 0.875rem; font-weight: 500; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-primary:hover:not(:disabled) { background: var(--primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-secondary:hover:not(:disabled) { background: var(--border-light); }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.78rem; }
  `],
})
export class PaiementModalComponent implements OnInit {
  @Input({ required: true }) facture!: Facture;
  @Input() comptesBancaires: CompteBancaire[] = [];
  @Output() close = new EventEmitter<void>();
  @Output() factureUpdated = new EventEmitter<void>();

  private facturationApi = inject(FacturationApiService);
  private destroyRef = inject(DestroyRef);

  paiements = signal<Paiement[]>([]);
  saving = signal(false);
  error = signal('');

  paiementForm = { montant: 0, date_paiement: '', mode: 'VIREMENT', compte_bancaire_id: 0, reference: '' };

  ngOnInit(): void {
    this.paiementForm = {
      montant: Number(this.facture.total_ttc),
      date_paiement: new Date().toISOString().slice(0, 16),
      mode: 'VIREMENT',
      compte_bancaire_id: this.comptesBancaires[0]?.id ?? 0,
      reference: '',
    };
    this.loadPaiements();
  }

  private loadSolde(): void {
    this.facturationApi.getSoldeFacture(this.facture.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({ next: (s) => this.paiementForm.montant = Number(s.reste_du), error: () => {} });
  }

  loadPaiements(): void {
    this.loadSolde();
    this.facturationApi.listPaiements(this.facture.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (list) => this.paiements.set(list),
        error: (err: any) => this.error.set(getApiErrorMessage(err, 'Impossible de charger les paiements.')),
      });
  }

  createPaiement(): void {
    if (!this.paiementForm.compte_bancaire_id) return;
    if (!this.paiementForm.date_paiement) { this.error.set('La date de paiement est requise.'); return; }
    const parsedDate = new Date(this.paiementForm.date_paiement);
    if (Number.isNaN(parsedDate.getTime())) { this.error.set('Date de paiement invalide.'); return; }

    this.saving.set(true);
    this.error.set('');
    this.facturationApi.createPaiement(this.facture.id, {
      montant: Number(this.paiementForm.montant),
      date_paiement: parsedDate.toISOString(),
      mode: this.paiementForm.mode,
      compte_bancaire_id: Number(this.paiementForm.compte_bancaire_id),
      reference: this.paiementForm.reference || undefined,
    }).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.saving.set(false);
        this.loadPaiements();
        this.factureUpdated.emit();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Paiement impossible.'));
        this.saving.set(false);
      },
    });
  }

  cancelPaiement(p: Paiement): void {
    if (!confirm('Annuler ce paiement ?')) return;
    this.saving.set(true);
    this.facturationApi.cancelPaiement(p.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.saving.set(false);
        this.loadPaiements();
        this.factureUpdated.emit();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Annulation impossible.'));
        this.saving.set(false);
      },
    });
  }
}
