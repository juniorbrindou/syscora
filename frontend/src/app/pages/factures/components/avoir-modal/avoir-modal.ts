import { Component, DestroyRef, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { FacturationApiService } from '../../../../services/api/facturation-api.service';
import { Facture } from '../../../../models';
import { getApiErrorMessage } from '../../../../utils/api-error';

interface AvoirLigne {
  inclure: boolean;
  designation: string;
  quantite: number;
  quantite_max: number;
  prix_unitaire_ht: number;
  taux: number;
  taux_tva_id: number | null;
}

@Component({
  selector: 'app-avoir-modal',
  standalone: true,
  imports: [DecimalPipe, FormsModule],
  template: `
    <div class="modal-backdrop" (click)="close.emit()"></div>
    <div class="modal">
      <div class="modal-header">
        <h2>Créer un avoir — Facture {{ facture.numero }}</h2>
        <button class="modal-close" (click)="close.emit()">✕</button>
      </div>
      <div class="modal-body">
        @if (error()) {
          <div class="alert-error">{{ error() }}</div>
        }
        <div class="form-row">
          <div class="form-group">
            <label>Facture d'origine</label>
            <input type="text" class="form-control" [value]="facture.numero" disabled />
          </div>
          <div class="form-group">
            <label>Date de l'avoir *</label>
            <input type="date" class="form-control" [(ngModel)]="avoirForm.date_avoir" />
          </div>
        </div>
        <div class="form-group">
          <label>Motif *</label>
          <input type="text" class="form-control" [(ngModel)]="avoirForm.motif"
                 placeholder="Ex : remise commerciale, retour marchandise, erreur de facturation" />
        </div>

        <table class="table">
          <thead>
            <tr>
              <th></th><th>Désignation</th>
              <th class="text-right">Qté max</th><th class="text-right">Qté avoir</th>
              <th class="text-right">PU HT</th><th class="text-right">TVA %</th>
              <th class="text-right">TTC ligne</th>
            </tr>
          </thead>
          <tbody>
            @for (l of avoirForm.lignes; track $index) {
              <tr [class.ligne--exclue]="!l.inclure">
                <td><input type="checkbox" [(ngModel)]="l.inclure" /></td>
                <td>{{ l.designation }}</td>
                <td class="text-right">{{ l.quantite_max | number:'1.0-4' }}</td>
                <td class="text-right">
                  <input type="number" class="form-control qte" [(ngModel)]="l.quantite"
                         [max]="l.quantite_max" min="0" step="any" [disabled]="!l.inclure" />
                </td>
                <td class="text-right">{{ l.prix_unitaire_ht | number:'1.2-2' }} €</td>
                <td class="text-right">{{ l.taux }} %</td>
                <td class="text-right">{{ ligneAvoirTtc(l) | number:'1.2-2' }} €</td>
              </tr>
            }
          </tbody>
        </table>

        <div class="avoir-recap">
          <span>HT : <strong>{{ totaux().ht | number:'1.2-2' }} €</strong></span>
          <span>TVA : <strong>{{ totaux().tva | number:'1.2-2' }} €</strong></span>
          <span [class.depassement]="totaux().ttc > facture.total_ttc">
            TTC : <strong>{{ totaux().ttc | number:'1.2-2' }} €</strong>
            / max {{ facture.total_ttc | number:'1.2-2' }} €
          </span>
        </div>
      </div>
      <div class="modal-footer">
        <button class="btn btn-secondary" (click)="close.emit()">Annuler</button>
        <button class="btn btn-secondary" (click)="save(false)" [disabled]="saving() || !valide()">
          Enregistrer en brouillon
        </button>
        <button class="btn btn-primary" (click)="save(true)" [disabled]="saving() || !valide()">
          {{ saving() ? 'Enregistrement…' : 'Enregistrer et émettre' }}
        </button>
      </div>
    </div>
  `,
  styles: [`
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
             background: var(--bg-card, white); border-radius: 12px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
             width: min(760px, 96vw); max-height: 92vh; display: flex; flex-direction: column;
             z-index: 101; animation: slideIn .2s; }
    @keyframes slideIn { from { transform: translate(-50%,-48%); opacity: 0; } to { transform: translate(-50%,-50%); opacity: 1; } }
    .modal-header { display: flex; justify-content: space-between; align-items: center;
                    padding: 1.25rem 1.5rem; border-bottom: 1px solid #f3f4f6; }
    .modal-header h2 { margin: 0; font-size: 1.15rem; font-weight: 700; }
    .modal-close { background: none; border: none; font-size: 1.2rem; cursor: pointer; color: #9ca3af;
                   padding: 0.25rem; border-radius: 4px; }
    .modal-close:hover { color: #374151; background: #f3f4f6; }
    .modal-body { padding: 1.5rem; overflow-y: auto; flex: 1; }
    .modal-footer { padding: 1rem 1.5rem; border-top: 1px solid #f3f4f6;
                    display: flex; justify-content: flex-end; gap: 0.75rem; }
    .form-row { display: flex; gap: 1rem; margin-bottom: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.4rem; flex: 1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; color: #374151; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid #d1d5db; border-radius: 6px;
                    font-size: 0.875rem; width: 100%; box-sizing: border-box; }
    .qte { width: 90px; text-align: right; padding: 0.3rem 0.45rem; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.6rem; text-align: left; border-bottom: 1px solid #f3f4f6; }
    .table th { font-weight: 600; color: #6b7280; font-size: 0.75rem; text-transform: uppercase; }
    .text-right { text-align: right !important; }
    .ligne--exclue td { opacity: 0.45; }
    .avoir-recap { display: flex; gap: 1.5rem; justify-content: flex-end;
                   margin-top: 0.75rem; font-size: 0.9rem; flex-wrap: wrap; }
    .avoir-recap .depassement { color: #dc2626; }
    .alert-error { padding: 0.75rem 1rem; background: #fee2e2; border-left: 4px solid #ef4444;
                   border-radius: 4px; font-size: 0.875rem; color: #991b1b; margin-bottom: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer;
           font-size: 0.875rem; font-weight: 500; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: #6366f1; color: white; }
    .btn-primary:hover:not(:disabled) { background: #4f46e5; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn-secondary:hover:not(:disabled) { background: #e5e7eb; }
  `],
})
export class AvoirModalComponent implements OnInit {
  @Input({ required: true }) facture!: Facture;
  @Output() close = new EventEmitter<void>();
  @Output() avoirSaved = new EventEmitter<string>();

  private facturationApi = inject(FacturationApiService);
  private destroyRef = inject(DestroyRef);

  saving = signal(false);
  error = signal('');

  avoirForm: { date_avoir: string; motif: string; lignes: AvoirLigne[] } =
    { date_avoir: '', motif: '', lignes: [] };

  ngOnInit(): void {
    this.avoirForm = {
      date_avoir: new Date().toISOString().slice(0, 10),
      motif: '',
      lignes: this.facture.lignes.map((l) => ({
        inclure: true,
        designation: l.designation,
        quantite: Number(l.quantite),
        quantite_max: Number(l.quantite),
        prix_unitaire_ht: Number(l.prix_unitaire_ht),
        taux: Number(l.taux_tva?.taux ?? 0),
        taux_tva_id: l.taux_tva_id ?? null,
      })),
    };
  }

  private ligneHt(l: AvoirLigne): number {
    return Math.round(Number(l.quantite) * Number(l.prix_unitaire_ht) * 100) / 100;
  }

  private ligneTva(l: AvoirLigne): number {
    return Math.round(this.ligneHt(l) * Number(l.taux)) / 100;
  }

  ligneAvoirTtc(l: AvoirLigne): number {
    if (!l.inclure) return 0;
    return this.ligneHt(l) + this.ligneTva(l);
  }

  totaux(): { ht: number; tva: number; ttc: number } {
    let ht = 0, tva = 0;
    for (const l of this.avoirForm.lignes) {
      if (!l.inclure) continue;
      ht += this.ligneHt(l);
      tva += this.ligneTva(l);
    }
    ht = Math.round(ht * 100) / 100;
    tva = Math.round(tva * 100) / 100;
    return { ht, tva, ttc: Math.round((ht + tva) * 100) / 100 };
  }

  valide(): boolean {
    if (!this.avoirForm.motif.trim() || !this.avoirForm.date_avoir) return false;
    const lignes = this.avoirForm.lignes.filter((l) => l.inclure && l.quantite > 0);
    if (lignes.length === 0) return false;
    if (lignes.some((l) => l.quantite > l.quantite_max)) return false;
    return this.totaux().ttc <= Number(this.facture.total_ttc);
  }

  save(emettre: boolean): void {
    if (!this.valide()) return;
    this.saving.set(true);
    this.error.set('');

    const payload = {
      facture_origine_id: this.facture.id,
      date_avoir: new Date(this.avoirForm.date_avoir).toISOString(),
      motif: this.avoirForm.motif.trim(),
      lignes: this.avoirForm.lignes
        .filter((l) => l.inclure && l.quantite > 0)
        .map((l) => ({
          designation: l.designation,
          quantite: l.quantite,
          prix_unitaire_ht: l.prix_unitaire_ht,
          montant_ht: this.ligneHt(l),
          montant_tva: this.ligneTva(l),
          montant_ttc: this.ligneHt(l) + this.ligneTva(l),
          taux_tva_id: l.taux_tva_id,
        })),
    };

    this.facturationApi.createAvoir(payload).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (avoir) => {
        if (!emettre) {
          this.saving.set(false);
          this.close.emit();
          this.avoirSaved.emit(`Avoir ${avoir.numero_avoir} enregistré en brouillon.`);
          return;
        }
        this.facturationApi.emettreAvoir(avoir.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
          next: (emis) => {
            this.saving.set(false);
            this.close.emit();
            this.avoirSaved.emit(`Avoir ${emis.numero_avoir} émis.`);
          },
          error: (err: any) => {
            this.saving.set(false);
            this.error.set(getApiErrorMessage(err, "L'avoir a été créé en brouillon mais l'émission a échoué."));
          },
        });
      },
      error: (err: any) => {
        this.saving.set(false);
        this.error.set(getApiErrorMessage(err, "Création de l'avoir impossible."));
      },
    });
  }
}
