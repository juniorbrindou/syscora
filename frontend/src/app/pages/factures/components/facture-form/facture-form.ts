import { Component, DestroyRef, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { DeviseService } from '../../../../shared/devise/devise.service';
import { MontantPipe } from '../../../../shared/devise/montant.pipe';
import { appliquerTvaParDefaut, defaultTvaId } from '../../../../utils/tva.utils';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { FacturationApiService } from '../../../../services/api/facturation-api.service';
import { Article, Facture, TauxTVA, Tiers, TiersCreateRequest } from '../../../../models';
import { SearchableSelectComponent } from '../../../../components/ui/searchable-select';
import { getApiErrorMessage } from '../../../../utils/api-error';

interface LigneForm {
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
  selector: 'app-facture-form',
  standalone: true,
  imports: [MontantPipe, FormsModule, SearchableSelectComponent],
  template: `
    <!-- Mini-modal : création rapide de tiers -->
    @if (showTiersForm()) {
      <div class="modal-backdrop modal-backdrop--tiers" (click)="closeTiersForm()"></div>
      <div class="modal modal--tiers">
        <div class="modal-header">
          <h2>Nouveau tiers</h2>
          <button class="modal-close" (click)="closeTiersForm()">✕</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>Raison sociale *</label>
            <input type="text" class="form-control" [(ngModel)]="tiersForm.raison_sociale"
                   (ngModelChange)="onTiersRaisonChange()"
                   placeholder="Nom de la société ou du contact" autofocus />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Code *</label>
              <input type="text" class="form-control" [(ngModel)]="tiersForm.code"
                     (ngModelChange)="tiersForm._codeTouched = true"
                     placeholder="Ex: CLI-001" style="text-transform:uppercase" />
            </div>
            <div class="form-group">
              <label>Type *</label>
              <select class="form-control" [(ngModel)]="tiersForm.type">
                <option value="CLIENT">Client</option>
                <option value="FOURNISSEUR">Fournisseur</option>
                <option value="LES_DEUX">Les deux</option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label>Email</label>
            <input type="email" class="form-control" [(ngModel)]="tiersForm.email"
                   placeholder="contact@exemple.fr" />
          </div>
          @if (tiersFormError()) {
            <div class="alert-error">{{ tiersFormError() }}</div>
          }
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" (click)="closeTiersForm()">Annuler</button>
          <button class="btn btn-primary" (click)="saveTiers()" [disabled]="savingTiers()">
            {{ savingTiers() ? 'Création…' : 'Créer le tiers' }}
          </button>
        </div>
      </div>
    }

    <!-- Modal principale -->
    <div class="modal-backdrop" (click)="close.emit()"></div>
    <div class="modal">
      <div class="modal-header">
        <h2>{{ facture ? 'Modifier le brouillon ' + facture.numero : 'Nouvelle facture' }}</h2>
        <button class="modal-close" (click)="close.emit()">✕</button>
      </div>
      <div class="modal-body">
        <div class="form-row form-row--head">
          <div class="form-group type-picker">
            <label id="facture-type-label">Type *</label>
            <div class="type-badges" role="radiogroup" aria-labelledby="facture-type-label">
              <button type="button" class="badge badge--vente badge--pick"
                      role="radio" [attr.aria-checked]="form.type === 'VENTE'"
                      [class.badge--pick-active]="form.type === 'VENTE'"
                      (click)="setFormType('VENTE')" (keydown)="onTypeKeydown($event, 'VENTE')">Vente</button>
              <button type="button" class="badge badge--achat badge--pick"
                      role="radio" [attr.aria-checked]="form.type === 'ACHAT'"
                      [class.badge--pick-active]="form.type === 'ACHAT'"
                      (click)="setFormType('ACHAT')" (keydown)="onTypeKeydown($event, 'ACHAT')">Achat</button>
            </div>
            <span class="type-hint">{{ form.type === 'VENTE' ? 'Facture client' : 'Facture fournisseur' }}</span>
          </div>
          <div class="form-group flex-2">
            <label class="label-with-action">
              Tiers *
              <button type="button" class="btn-add-tiers" (click)="openTiersForm()">+ Nouveau tiers</button>
            </label>
            <app-searchable-select [options]="tiersOptions()" placeholder="— Sélectionner un tiers —"
              searchPlaceholder="Rechercher un tiers…" [allowClear]="false" [(ngModel)]="form.tiers_id">
            </app-searchable-select>
          </div>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label>Date de facturation *</label>
            <input type="date" class="form-control" [(ngModel)]="form.date_facture" />
          </div>
          <div class="form-group">
            <label>Date d'échéance</label>
            <input type="date" class="form-control" [(ngModel)]="form.date_echeance" />
          </div>
          <div class="form-group">
            <label>Référence externe</label>
            <input type="text" class="form-control" [(ngModel)]="form.reference_externe" placeholder="Ex: BC-2025-001" />
          </div>
        </div>

        <div class="form-group">
          <label>Notes</label>
          <textarea class="form-control" [(ngModel)]="form.notes" rows="2"
                    placeholder="Conditions de paiement, mentions légales…"></textarea>
        </div>

        <div class="section-title">
          <span>Lignes de facturation</span>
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
                             [(ngModel)]="ligne.designation" (ngModelChange)="calcLigne(i)"
                             placeholder="Description du produit/service" /></td>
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
          {{ saving() ? 'Enregistrement…' : (facture ? 'Enregistrer les modifications' : 'Enregistrer en brouillon') }}
        </button>
      </div>
    </div>
  `,
  styles: [`
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; animation: fadeIn .15s; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
             background: var(--bg-card); border-radius: 4px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
             width: min(860px, 96vw); max-height: 92vh; display: flex; flex-direction: column;
             z-index: 101; animation: slideIn .2s; }
    .modal--tiers { z-index: 103; width: min(460px, 96vw); max-height: 80vh; }
    .modal-backdrop--tiers { z-index: 102; background: rgba(0,0,0,.25); }
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes slideIn { from { transform: translate(-50%,-48%); opacity: 0; } to { transform: translate(-50%,-50%); opacity: 1; } }
    .modal-header { display: flex; justify-content: space-between; align-items: center;
                    padding: 1.25rem 1.5rem; border-bottom: 1px solid var(--neutral-bg); }
    .modal-header h2 { margin: 0; font-size: 1.15rem; font-weight: 700; }
    .modal-close { background: none; border: none; font-size: 1.2rem; cursor: pointer; color: var(--text-tertiary);
                   padding: 0.25rem; border-radius: 4px; }
    .modal-close:hover { color: var(--text-primary); background: var(--neutral-bg); }
    .modal-body { padding: 1.5rem; overflow-y: auto; flex: 1; }
    .modal-footer { padding: 1rem 1.5rem; border-top: 1px solid var(--neutral-bg); display: flex; justify-content: flex-end; gap: 0.75rem; }
    .form-row { display: flex; gap: 1rem; margin-bottom: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.4rem; flex: 1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; color: var(--text-primary); }
    .flex-2 { flex: 2; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px; font-size: 0.875rem; width: 100%; box-sizing: border-box; }
    .form-control:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px color-mix(in srgb, var(--primary) 15%, transparent); }
    textarea.form-control { resize: vertical; }
    .form-control-sm { padding: 0.35rem 0.5rem; font-size: 0.82rem; }
    .type-picker { flex: 0 0 auto; min-width: 11rem; }
    .type-badges { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .badge--pick { cursor: pointer; border: 2px solid transparent; font-family: inherit; font-size: 0.85rem;
                   padding: 0.45rem 1rem; border-radius: 999px; transition: opacity .12s, box-shadow .12s; }
    .badge--pick:not(.badge--pick-active) { opacity: 0.65; background: transparent; }
    .badge--vente { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--achat { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--pick.badge--vente:not(.badge--pick-active) { border-color: var(--primary); }
    .badge--pick.badge--achat:not(.badge--pick-active) { border-color: #fcd34d; }
    .badge--pick.badge--pick-active { opacity: 1; font-weight: 600; box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 18%, transparent); }
    .badge--pick:hover { opacity: 1; }
    .badge--pick:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
    .type-hint { font-size: 0.75rem; color: var(--text-secondary); margin-top: 0.15rem; }
    .label-with-action { display: flex; justify-content: space-between; align-items: center; }
    .btn-add-tiers { background: none; border: 1px dashed var(--primary); color: var(--primary); border-radius: 4px;
                     font-size: 0.72rem; font-weight: 600; padding: 0.15rem 0.5rem; cursor: pointer;
                     white-space: nowrap; transition: background .15s; line-height: 1.4; }
    .btn-add-tiers:hover { background: var(--primary-bg); }
    .section-title { display: flex; justify-content: space-between; align-items: center;
                     font-size: 0.85rem; font-weight: 700; color: var(--text-primary);
                     margin: 1.5rem 0 0.75rem; padding-bottom: 0.5rem; border-bottom: 2px solid var(--primary); }
    .lignes-table-wrapper { overflow: visible; }
    .lignes-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
    .lignes-table th { background: var(--bg-hover); padding: 0.5rem 0.6rem; font-size: 0.72rem; font-weight: 600;
 color: var(--text-secondary); border-bottom: 1px solid var(--border-light); }
    .lignes-table td { padding: 0.4rem; border-bottom: 1px solid var(--neutral-bg); vertical-align: middle; }
    .ligne-row:last-child td { border-bottom: none; }
    .col-num { width: 100px; } .col-tva { width: 140px; } .col-del { width: 36px; } .col-article { width: 170px; }
    .text-right { text-align: right !important; }
    .computed { color: var(--text-primary); font-size: 0.82rem; white-space: nowrap; padding: 0 0.5rem; }
    .btn-del { background: none; border: none; color: var(--danger); cursor: pointer; font-size: 0.9rem;
               width: 28px; height: 28px; border-radius: 4px; display: flex; align-items: center; justify-content: center; }
    .btn-del:hover { background: var(--danger-bg); }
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
    .btn-primary:hover:not(:disabled) { background: var(--primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-secondary:hover:not(:disabled) { background: var(--border-light); }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.78rem; }
    @media (max-width: 760px) {
      .modal { top: 8px; left: 8px; right: 8px; bottom: 8px; width: auto;
               max-height: none; transform: none; }
      .modal-header, .modal-body, .modal-footer { padding-inline: 1rem; }
      .form-row { flex-direction: column; gap: 0.75rem; }
      .modal-footer, .section-title { align-items: stretch; flex-direction: column; }
      .modal-footer .btn, .section-title .btn { justify-content: center; width: 100%; }
      .lignes-table { min-width: 760px; }
      .totaux { align-items: stretch; }
      .total-row { gap: 1rem; justify-content: space-between; }
    }
  `],
})
export class FactureFormComponent implements OnInit {
  devise = inject(DeviseService);
  @Input({ required: true }) tauxTVA: TauxTVA[] = [];
  @Input({ required: true }) tiers: Tiers[] = [];
  @Input() articles: Article[] = [];
  @Input() facture: Facture | null = null;
  @Output() close = new EventEmitter<void>();
  @Output() saved = new EventEmitter<void>();
  @Output() tiersAdded = new EventEmitter<Tiers>();

  private facturationApi = inject(FacturationApiService);
  private destroyRef = inject(DestroyRef);

  saving = signal(false);
  formError = signal('');
  showTiersForm = signal(false);
  savingTiers = signal(false);
  tiersFormError = signal('');
  tiersForm = this.emptyTiersForm();

  form: {
    type: string; tiers_id: number | '';
    date_facture: string; date_echeance: string;
    reference_externe: string; notes: string;
    lignes: LigneForm[];
  } = this.emptyForm();

  get totalHT(): number { return this.form.lignes.reduce((s, l) => s + (l.montant_ht ?? 0), 0); }
  get totalTVA(): number { return this.form.lignes.reduce((s, l) => s + (l.montant_tva ?? 0), 0); }
  get totalTTC(): number { return this.form.lignes.reduce((s, l) => s + (l.montant_ttc ?? 0), 0); }

  tiersOptions() {
    return this.tiers.map(t => ({ value: t.id, label: t.raison_sociale, sub: t.type + (t.siret ? ` · ${t.siret}` : '') }));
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

  setFormType(type: 'VENTE' | 'ACHAT'): void { this.form.type = type; }

  onTypeKeydown(event: KeyboardEvent, current: 'VENTE' | 'ACHAT'): void {
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      event.preventDefault();
      this.form.type = current === 'VENTE' ? 'ACHAT' : 'VENTE';
    } else if (event.key === ' ' || event.key === 'Enter') {
      event.preventDefault();
      this.setFormType(current);
    }
  }

  ngOnInit(): void {
    if (this.facture) {
      const f = this.facture;
      this.form = {
        type: f.type, tiers_id: f.tiers_id,
        date_facture: f.date_facture.slice(0, 10), date_echeance: f.date_echeance?.slice(0, 10) ?? '',
        reference_externe: f.reference_externe ?? '', notes: f.notes ?? '',
        lignes: f.lignes.map(l => ({
          article_id: '' as number | '', designation: l.designation, quantite: Number(l.quantite),
          prix_unitaire_ht: Number(l.prix_unitaire_ht), taux_tva_id: l.taux_tva_id,
          montant_ht: Number(l.montant_ht), montant_tva: Number(l.montant_tva), montant_ttc: Number(l.montant_ttc),
        })),
      };
      return;
    }
    appliquerTvaParDefaut(this.form.lignes, this.tauxTVA);
  }

  addLigne(): void {
    this.form.lignes.push({
      article_id: '', designation: '', quantite: 1, prix_unitaire_ht: 0,
      taux_tva_id: defaultTvaId(this.tauxTVA),
      montant_ht: 0, montant_tva: 0, montant_ttc: 0,
    });
  }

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
    if (!this.form.tiers_id) { this.formError.set('Veuillez sélectionner un tiers.'); return; }
    if (!this.form.date_facture) { this.formError.set('La date de facturation est requise.'); return; }
    if (this.form.lignes.some(l => !l.designation.trim())) { this.formError.set('Chaque ligne doit avoir une désignation.'); return; }
    if (this.form.lignes.some(l => l.quantite <= 0)) { this.formError.set('La quantité doit être supérieure à 0.'); return; }

    this.formError.set('');
    this.saving.set(true);

    const payload = {
      tiers_id: +this.form.tiers_id,
      type: this.form.type,
      date_facture: this.form.date_facture,
      date_echeance: this.form.date_echeance || undefined,
      reference_externe: this.form.reference_externe || undefined,
      notes: this.form.notes || undefined,
      lignes: this.form.lignes.map(l => ({
        designation: l.designation,
        quantite: l.quantite,
        prix_unitaire_ht: l.prix_unitaire_ht,
        taux_tva_id: +l.taux_tva_id,
      })),
    };

    const requete = this.facture ? this.facturationApi.updateFacture(this.facture.id, payload) : this.facturationApi.createFacture(payload);
    requete.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.saving.set(false);
        this.close.emit();
        this.saved.emit();
      },
      error: (err: any) => {
        this.saving.set(false);
        this.formError.set(err?.error?.message ?? 'Erreur lors de la création de la facture.');
      },
    });
  }

  openTiersForm(): void {
    this.tiersForm = this.emptyTiersForm();
    this.tiersFormError.set('');
    this.showTiersForm.set(true);
  }

  closeTiersForm(): void { this.showTiersForm.set(false); }

  onTiersRaisonChange(): void {
    if (!this.tiersForm._codeTouched && this.tiersForm.raison_sociale) {
      this.tiersForm.code = this.tiersForm.raison_sociale
        .normalize('NFD').replace(/[̀-ͯ]/g, '')
        .toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 6);
    }
  }

  saveTiers(): void {
    if (!this.tiersForm.code.trim()) { this.tiersFormError.set('Le code est requis.'); return; }
    if (!this.tiersForm.raison_sociale.trim()) { this.tiersFormError.set('La raison sociale est requise.'); return; }

    this.savingTiers.set(true);
    const payload: TiersCreateRequest = {
      code: this.tiersForm.code.trim().toUpperCase(),
      raison_sociale: this.tiersForm.raison_sociale.trim(),
      type: this.tiersForm.type as TiersCreateRequest['type'],
      email: this.tiersForm.email || undefined,
    };

    this.facturationApi.createTiers(payload).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (created: any) => {
        this.savingTiers.set(false);
        this.tiers = [...this.tiers, created];
        this.form.tiers_id = created.id;
        this.closeTiersForm();
        this.tiersAdded.emit(created);
      },
      error: (err: any) => {
        this.savingTiers.set(false);
        this.tiersFormError.set(err?.error?.message ?? 'Erreur lors de la création du tiers.');
      },
    });
  }

  private emptyTiersForm() {
    return { code: '', raison_sociale: '', type: 'CLIENT', email: '', _codeTouched: false };
  }

  private emptyForm() {
    return {
      type: 'VENTE',
      tiers_id: '' as number | '',
      date_facture: new Date().toISOString().slice(0, 10),
      date_echeance: '', reference_externe: '', notes: '',
      lignes: [{ article_id: '' as number | '', designation: '', quantite: 1, prix_unitaire_ht: 0, taux_tva_id: 0, montant_ht: 0, montant_tva: 0, montant_ttc: 0 }],
    };
  }
}
