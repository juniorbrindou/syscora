import { Component, DestroyRef, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { DeviseService } from '../../../../shared/devise/devise.service';
import { MontantPipe } from '../../../../shared/devise/montant.pipe';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { appliquerTvaParDefaut, defaultTvaId } from '../../../../utils/tva.utils';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { FacturationApiService } from '../../../../services/api/facturation-api.service';
import { Article, Devis, TauxTVA, Tiers } from '../../../../models';
import { SearchableSelectComponent } from '../../../../components/ui/searchable-select';
import { getApiErrorMessage } from '../../../../utils/api-error';

interface LigneDevisForm {
  article_id: number | '';
  designation: string;
  quantite: number;
  prix_unitaire_ht: number;
  taux_tva_id: number;
  montant_ht: number;
  montant_tva: number;
  montant_ttc: number;
}

@Component({
  selector: 'app-devis-form',
  standalone: true,
  imports: [MontantPipe, FormsModule, SearchableSelectComponent],
  template: `
    <div class="modal-backdrop" (click)="close.emit()"></div>
    <div class="modal">
      <div class="modal-header">
        <h2>{{ devis ? 'Modifier le devis ' + devis.numero : 'Nouveau devis' }}</h2>
        <button class="modal-close" (click)="close.emit()">✕</button>
      </div>
      <div class="modal-body">
        <div class="form-row">
          <div class="form-group flex-2">
            <label>Client *</label>
            <app-searchable-select [options]="tiersOptions()" placeholder="— Sélectionner un client —"
              searchPlaceholder="Rechercher…" [allowClear]="false" [(ngModel)]="form.tiers_id">
            </app-searchable-select>
          </div>
          <div class="form-group">
            <label>Date du devis *</label>
            <input type="date" class="form-control" [(ngModel)]="form.date_devis" />
          </div>
          <div class="form-group">
            <label>Valable jusqu'au *</label>
            <input type="date" class="form-control" [(ngModel)]="form.date_validite" />
          </div>
        </div>

        <div class="form-group">
          <label>Notes</label>
          <textarea class="form-control" [(ngModel)]="form.notes" rows="2"
                    placeholder="Conditions, mentions particulières…"></textarea>
        </div>

        <div class="section-title">
          <span>Lignes du devis</span>
          <button class="btn btn-secondary btn-sm" (click)="addLigne()">+ Ajouter une ligne</button>
        </div>

        <div class="lignes-table-wrapper">
          <table class="lignes-table">
            <thead>
              <tr>
                @if (articles.length > 0) { <th class="col-article">Article</th> }
                <th>Désignation</th><th class="col-num">Qté</th><th class="col-num">PU HT ({{ devise.symbole() }})</th>
                <th class="col-tva">TVA</th><th class="col-num text-right">HT</th>
                <th class="col-num text-right">TTC</th><th class="col-del"></th>
              </tr>
            </thead>
            <tbody>
              @for (ligne of form.lignes; track $index; let i = $index) {
                <tr class="ligne-row">
                  @if (articles.length > 0) {
                    <td><app-searchable-select [options]="articleOptions()" placeholder="—"
                          searchPlaceholder="Rechercher un article…" [allowClear]="true"
                          [(ngModel)]="ligne.article_id" (valueChange)="onArticleSelected(i)"></app-searchable-select></td>
                  }
                  <td><input type="text" class="form-control form-control-sm"
                             [(ngModel)]="ligne.designation" placeholder="Description" /></td>
                  <td><input type="number" class="form-control form-control-sm text-right"
                             [(ngModel)]="ligne.quantite" min="0.001" step="0.001" (ngModelChange)="calcLigne(i)" /></td>
                  <td><input type="number" class="form-control form-control-sm text-right"
                             [(ngModel)]="ligne.prix_unitaire_ht" min="0" step="0.01" (ngModelChange)="calcLigne(i)" /></td>
                  <td><app-searchable-select [options]="tvaOptions()" placeholder="TVA" [allowClear]="false"
                        [(ngModel)]="ligne.taux_tva_id" (valueChange)="calcLigne(i)"></app-searchable-select></td>
                  <td class="text-right computed">{{ ligne.montant_ht | montant }}</td>
                  <td class="text-right computed"><strong>{{ ligne.montant_ttc | montant }}</strong></td>
                  <td>
                    @if (form.lignes.length > 1) {
                      <button class="btn-del" (click)="removeLigne(i)" title="Supprimer">✕</button>
                    }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>

        <div class="totaux">
          <div class="total-row"><span>Total HT</span><span>{{ totalHT | montant }}</span></div>
          <div class="total-row"><span>Total TVA</span><span>{{ totalTVA | montant }}</span></div>
          <div class="total-row total-ttc"><span>Total TTC</span><span>{{ totalTTC | montant }}</span></div>
        </div>

        @if (formError()) {
          <div class="alert-error">{{ formError() }}</div>
        }
      </div>
      <div class="modal-footer">
        <button class="btn btn-secondary" (click)="close.emit()">Annuler</button>
        <button class="btn btn-primary" (click)="save()" [disabled]="saving()">
          {{ saving() ? 'Enregistrement…' : (devis ? 'Mettre à jour' : 'Créer le devis') }}
        </button>
      </div>
    </div>
  `,
  styles: [`
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
             background: var(--bg-card); border-radius: 4px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
             width: min(900px, 96vw); max-height: 92vh; display: flex; flex-direction: column; z-index: 101; }
    .modal-header { display: flex; justify-content: space-between; align-items: center;
                    padding: 1.25rem 1.5rem; border-bottom: 1px solid var(--neutral-bg); }
    .modal-header h2 { margin: 0; font-size: 1.15rem; font-weight: 700; }
    .modal-close { background: none; border: none; font-size: 1.2rem; cursor: pointer; color: var(--text-tertiary); }
    .modal-body { padding: 1.5rem; overflow-y: auto; flex: 1; }
    .modal-footer { padding: 1rem 1.5rem; border-top: 1px solid var(--neutral-bg); display: flex; justify-content: flex-end; gap: 0.75rem; }
    .form-row { display: flex; gap: 1rem; margin-bottom: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.4rem; flex: 1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; color: var(--text-primary); }
    .flex-2 { flex: 2; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px; font-size: 0.875rem; width: 100%; box-sizing: border-box; }
    textarea.form-control { resize: vertical; }
    .form-control-sm { padding: 0.35rem 0.5rem; font-size: 0.82rem; }
    .section-title { display: flex; justify-content: space-between; align-items: center;
                     font-size: 0.85rem; font-weight: 700; color: var(--text-primary);
                     margin: 1.5rem 0 0.75rem; padding-bottom: 0.5rem; border-bottom: 2px solid var(--primary); }
    .lignes-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
    .lignes-table th { background: var(--bg-hover); padding: 0.5rem 0.6rem; font-size: 0.72rem; font-weight: 600;
 color: var(--text-secondary); border-bottom: 1px solid var(--border-light); }
    .lignes-table td { padding: 0.4rem; border-bottom: 1px solid var(--neutral-bg); vertical-align: middle; }
    .col-num { width: 100px; } .col-tva { width: 140px; } .col-del { width: 36px; } .col-article { width: 170px; }
    .text-right { text-align: right !important; }
    .computed { color: var(--text-primary); font-size: 0.82rem; white-space: nowrap; padding: 0 0.5rem; }
    .btn-del { background: none; border: none; color: var(--danger); cursor: pointer; font-size: 0.9rem; }
    .totaux { display: flex; flex-direction: column; align-items: flex-end; gap: 0.3rem;
              margin-top: 1rem; padding: 1rem; background: var(--bg-hover); border-radius: 4px; }
    .total-row { display: flex; gap: 3rem; font-size: 0.875rem; color: var(--text-primary); }
    .total-row span:last-child { min-width: 120px; text-align: right; }
    .total-ttc { font-size: 1rem; font-weight: 700; color: var(--text-primary); padding-top: 0.5rem;
                 border-top: 1px solid var(--border-color); margin-top: 0.25rem; }
    .alert-error { padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger);
                   border-radius: 4px; font-size: 0.875rem; color: var(--danger); margin-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer;
           font-size: 0.875rem; font-weight: 500; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.78rem; }
    @media (max-width: 760px) {
      .modal { top: 8px; left: 8px; right: 8px; bottom: 8px; width: auto; max-height: none; transform: none; }
      .form-row { flex-direction: column; gap: 0.75rem; }
      .lignes-table { min-width: 760px; }
      .lignes-table-wrapper { overflow-x: auto; }
    }
  `],
})
export class DevisFormComponent implements OnInit {
  devise = inject(DeviseService);
  @Input({ required: true }) tauxTVA: TauxTVA[] = [];
  @Input({ required: true }) tiers: Tiers[] = [];
  @Input() articles: Article[] = [];
  @Input() devis: Devis | null = null;
  @Output() close = new EventEmitter<void>();
  @Output() saved = new EventEmitter<void>();

  private facturationApi = inject(FacturationApiService);
  private destroyRef = inject(DestroyRef);

  saving = signal(false);
  formError = signal('');

  form: {
    tiers_id: number | '';
    date_devis: string;
    date_validite: string;
    notes: string;
    lignes: LigneDevisForm[];
  } = {
    tiers_id: '',
    date_devis: new Date().toISOString().slice(0, 10),
    date_validite: this.defaultValidite(),
    notes: '',
    lignes: [this.emptyLigne()],
  };

  ngOnInit(): void {
    if (this.devis) {
      this.form = {
        tiers_id: this.devis.tiers_id,
        date_devis: this.devis.date_devis.slice(0, 10),
        date_validite: this.devis.date_validite.slice(0, 10),
        notes: this.devis.notes ?? '',
        lignes: this.devis.lignes.map(l => ({
          article_id: l.article_id ?? '',
          designation: l.designation,
          quantite: Number(l.quantite),
          prix_unitaire_ht: Number(l.prix_unitaire_ht),
          taux_tva_id: l.taux_tva_id,
          montant_ht: Number(l.montant_ht),
          montant_tva: Number(l.montant_tva),
          montant_ttc: Number(l.montant_ttc),
        })),
      };
    }
    appliquerTvaParDefaut(this.form.lignes, this.tauxTVA);
  }

  get totalHT(): number { return this.form.lignes.reduce((s, l) => s + (l.montant_ht ?? 0), 0); }
  get totalTVA(): number { return this.form.lignes.reduce((s, l) => s + (l.montant_tva ?? 0), 0); }
  get totalTTC(): number { return this.form.lignes.reduce((s, l) => s + (l.montant_ttc ?? 0), 0); }

  tiersOptions() {
    return this.tiers.map(t => ({ value: t.id, label: t.raison_sociale, sub: t.code }));
  }

  tvaOptions() {
    return this.tauxTVA.map(t => ({ value: t.id, label: t.libelle, sub: `${t.taux} %` }));
  }

  articleOptions() {
    return this.articles
      .filter(a => a.is_active)
      .map(a => ({ value: a.id, label: a.designation, sub: `${a.code} · ${this.devise.montant(a.prix_unitaire_ht)} HT` }));
  }

  onArticleSelected(i: number): void {
    const ligne = this.form.lignes[i];
    const article = this.articles.find(a => a.id === +ligne.article_id);
    if (!article) return;
    ligne.designation = article.designation;
    ligne.prix_unitaire_ht = Number(article.prix_unitaire_ht);
    ligne.taux_tva_id = article.taux_tva_id;
    this.calcLigne(i);
  }

  addLigne(): void { this.form.lignes.push(this.emptyLigne()); }
  removeLigne(i: number): void { this.form.lignes.splice(i, 1); }

  calcLigne(i: number): void {
    const ligne = this.form.lignes[i];
    const tva = this.tauxTVA.find(t => t.id === +ligne.taux_tva_id);
    const ht = Math.round((ligne.quantite ?? 0) * (ligne.prix_unitaire_ht ?? 0) * 100) / 100;
    const tvaMontant = tva ? Math.round(ht * tva.taux) / 100 : 0;
    ligne.montant_ht = ht;
    ligne.montant_tva = tvaMontant;
    ligne.montant_ttc = Math.round((ht + tvaMontant) * 100) / 100;
  }

  save(): void {
    if (!this.form.tiers_id) { this.formError.set('Veuillez sélectionner un client.'); return; }
    if (!this.form.date_devis || !this.form.date_validite) { this.formError.set('Les dates sont requises.'); return; }
    if (this.form.date_validite <= this.form.date_devis) { this.formError.set('La date de validité doit être postérieure à la date du devis.'); return; }
    if (this.form.lignes.some(l => !l.designation.trim())) { this.formError.set('Chaque ligne doit avoir une désignation.'); return; }
    if (this.form.lignes.some(l => l.quantite <= 0)) { this.formError.set('La quantité doit être supérieure à 0.'); return; }

    this.formError.set('');
    this.saving.set(true);

    const payload = {
      tiers_id: +this.form.tiers_id,
      date_devis: this.form.date_devis,
      date_validite: this.form.date_validite,
      notes: this.form.notes || undefined,
      lignes: this.form.lignes.map(l => ({
        designation: l.designation,
        quantite: l.quantite,
        prix_unitaire_ht: l.prix_unitaire_ht,
        taux_tva_id: +l.taux_tva_id,
        article_id: l.article_id ? +l.article_id : undefined,
      })),
    };

    const request$ = this.devis
      ? this.facturationApi.updateDevis(this.devis.id, payload)
      : this.facturationApi.createDevis(payload);

    request$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.saving.set(false);
        this.close.emit();
        this.saved.emit();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.formError.set(getApiErrorMessage(err, 'Enregistrement impossible.'));
      },
    });
  }

  private emptyLigne(): LigneDevisForm {
    return {
      article_id: '', designation: '', quantite: 1, prix_unitaire_ht: 0,
      taux_tva_id: defaultTvaId(this.tauxTVA),
      montant_ht: 0, montant_tva: 0, montant_ttc: 0,
    };
  }

  private defaultValidite(): string {
    const d = new Date();
    d.setDate(d.getDate() + 30);
    return d.toISOString().slice(0, 10);
  }
}
