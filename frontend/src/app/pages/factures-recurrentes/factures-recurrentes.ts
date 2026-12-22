import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { DeviseService } from '../../shared/devise/devise.service';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { forkJoin } from 'rxjs';
import { DatePipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { ComptaApiService } from '../../services/api/compta-api.service';
import {
  Article, FactureRecurrente, PeriodiciteRecurrence, TauxTVA, Tiers,
} from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';
import { appliquerTvaParDefaut, defaultTvaId } from '../../utils/tva.utils';
import { SearchableSelectComponent } from '../../components/ui/searchable-select';

interface LigneRecForm {
  article_id: number | '';
  designation: string;
  quantite: number;
  prix_unitaire_ht: number;
  taux_tva_id: number;
}

const PERIODICITES: { value: PeriodiciteRecurrence; label: string }[] = [
  { value: 'MENSUELLE', label: 'Mensuelle' },
  { value: 'TRIMESTRIELLE', label: 'Trimestrielle' },
  { value: 'SEMESTRIELLE', label: 'Semestrielle' },
  { value: 'ANNUELLE', label: 'Annuelle' },
];

@Component({
  selector: 'app-factures-recurrentes',
  standalone: true,
  imports: [MontantPipe, DatePipe, NgClass, FormsModule, RouterLink, SearchableSelectComponent],
  template: `
    <div class="page-header">
      <div>
        <h1>Factures récurrentes</h1>
        <p class="subtitle">Abonnements et prestations périodiques — génération automatique quotidienne</p>
      </div>
      <button class="btn btn-primary" (click)="openForm(null)">+ Nouveau modèle</button>
    </div>

    @if (pageMessage()) { <div class="alert alert-success">{{ pageMessage() }}</div> }
    @if (pageError()) { <div class="alert alert-danger">{{ pageError() }}</div> }

    <div class="card">
      <table class="data-table">
        <thead>
          <tr><th>Libellé</th><th>Client</th><th>Périodicité</th><th>Prochaine émission</th><th>Générées</th><th>Statut</th><th></th></tr>
        </thead>
        <tbody>
          @for (m of modeles(); track m.id) {
            <tr>
              <td>{{ m.libelle }}</td>
              <td>{{ m.tiers?.raison_sociale ?? m.tiers_id }}</td>
              <td>{{ periodiciteLabel(m.periodicite) }}</td>
              <td [class.soon]="isSoon(m.prochaine_emission)">{{ m.prochaine_emission | date:'dd/MM/yyyy' }}</td>
              <td class="mono">{{ m.nb_factures_generees }}</td>
              <td><span class="badge" [ngClass]="m.is_active ? 'badge--success' : 'badge--paused'">{{ m.is_active ? 'Actif' : 'En pause' }}</span></td>
              <td class="actions">
                <button class="btn btn-secondary btn-sm" (click)="openForm(m)" title="Modifier">Modifier</button>
                <button class="btn btn-secondary btn-sm" (click)="toggle(m)">{{ m.is_active ? 'Pause' : 'Reprendre' }}</button>
                @if (m.is_active) {
                  <button class="btn btn-primary btn-sm" (click)="generer(m)">Générer maintenant</button>
                }
                <button class="btn btn-danger btn-sm" (click)="remove(m)" title="Supprimer">Supprimer</button>
              </td>
            </tr>
          } @empty {
            <tr><td colspan="7" class="empty-row">Aucun modèle récurrent</td></tr>
          }
        </tbody>
      </table>
      <div class="pagination">
        <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
        <span>{{ total() }} modèle(s)</span>
        <button class="btn btn-secondary" [disabled]="modeles().length < limit" (click)="nextPage()">Suivant →</button>
      </div>
    </div>

    @if (showForm()) {
      <div class="modal-backdrop" (click)="closeForm()"></div>
      <div class="modal">
        <div class="modal-header">
          <h2>{{ editing() ? 'Modifier le modèle' : 'Nouveau modèle récurrent' }}</h2>
          <button class="modal-close" (click)="closeForm()">✕</button>
        </div>
        <div class="modal-body">
          <div class="form-row">
            <div class="form-group flex-2">
              <label>Libellé *</label>
              <input type="text" class="form-control" [(ngModel)]="form.libelle" placeholder="Ex : Maintenance mensuelle" />
            </div>
            <div class="form-group flex-2">
              <label>Client *</label>
              <app-searchable-select [options]="tiersOptions()" placeholder="— Client —"
                [allowClear]="false" [(ngModel)]="form.tiers_id"></app-searchable-select>
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Périodicité *</label>
              <select class="form-control" [(ngModel)]="form.periodicite">
                @for (p of periodicites; track p.value) {
                  <option [value]="p.value">{{ p.label }}</option>
                }
              </select>
            </div>
            <div class="form-group">
              <label>Jour d'émission (1–28) *</label>
              <input type="number" class="form-control" [(ngModel)]="form.jour_emission" min="1" max="28" />
            </div>
            <div class="form-group">
              <label>Échéance (jours)</label>
              <input type="number" class="form-control" [(ngModel)]="form.echeance_jours" min="0" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Date de début *</label>
              <input type="date" class="form-control" [(ngModel)]="form.date_debut" />
            </div>
            <div class="form-group">
              <label>Date de fin (optionnelle)</label>
              <input type="date" class="form-control" [(ngModel)]="form.date_fin" />
            </div>
          </div>
          <div class="form-group">
            <label>Notes</label>
            <textarea class="form-control" [(ngModel)]="form.notes" rows="2"></textarea>
          </div>

          <div class="section-title">
            <span>Lignes du modèle</span>
            <button class="btn btn-secondary btn-sm" (click)="addLigne()">+ Ajouter une ligne</button>
          </div>

          <table class="lignes-table">
            <thead>
              <tr>
                @if (articles().length > 0) { <th class="col-article">Article</th> }
                <th>Désignation</th><th class="col-num">Qté</th><th class="col-num">PU HT ({{ devise.symbole() }})</th><th class="col-tva">TVA</th><th class="col-del"></th>
              </tr>
            </thead>
            <tbody>
              @for (ligne of form.lignes; track $index; let i = $index) {
                <tr>
                  @if (articles().length > 0) {
                    <td><app-searchable-select [options]="articleOptions()" placeholder="—"
                          [allowClear]="true" [(ngModel)]="ligne.article_id"
                          (valueChange)="onArticleSelected(i)"></app-searchable-select></td>
                  }
                  <td><input type="text" class="form-control form-control-sm" [(ngModel)]="ligne.designation" /></td>
                  <td><input type="number" class="form-control form-control-sm text-right" [(ngModel)]="ligne.quantite" min="0.001" step="0.001" /></td>
                  <td><input type="number" class="form-control form-control-sm text-right" [(ngModel)]="ligne.prix_unitaire_ht" min="0" step="0.01" /></td>
                  <td><app-searchable-select [options]="tvaOptions()" placeholder="TVA" [allowClear]="false"
                        [(ngModel)]="ligne.taux_tva_id"></app-searchable-select></td>
                  <td>
                    @if (form.lignes.length > 1) {
                      <button class="btn-del" (click)="removeLigne(i)">✕</button>
                    }
                  </td>
                </tr>
              }
            </tbody>
          </table>

          <div class="totaux">
            <span>Total HT prévisionnel : <strong>{{ totalHT | montant }}</strong></span>
          </div>

          @if (formError()) { <div class="alert-error">{{ formError() }}</div> }
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" (click)="closeForm()">Annuler</button>
          <button class="btn btn-primary" (click)="save()" [disabled]="saving()">
            {{ saving() ? 'Enregistrement…' : (editing() ? 'Mettre à jour' : 'Créer le modèle') }}
          </button>
        </div>
      </div>
    }

    @if (detail(); as m) {
      <div class="card mt-4">
        <h2 class="card-title">Factures générées — {{ m.libelle }}</h2>
        <table class="data-table">
          <thead><tr><th>Numéro</th><th>Date</th><th class="text-right">TTC</th><th>Statut</th></tr></thead>
          <tbody>
            @for (f of m.factures_generees ?? []; track f.id) {
              <tr>
                <td class="mono"><a routerLink="/factures">{{ f.numero }}</a></td>
                <td>{{ f.date_facture | date:'dd/MM/yyyy' }}</td>
                <td class="text-right mono">{{ f.total_ttc | montant }}</td>
                <td>{{ f.statut }}</td>
              </tr>
            } @empty {
              <tr><td colspan="4" class="empty-row">Aucune facture générée</td></tr>
            }
          </tbody>
        </table>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .subtitle { margin: 0.25rem 0 0; font-size: 0.85rem; color: var(--text-secondary); }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .card-title { font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .soon { color: var(--primary-dark); font-weight: 600; }
    .actions { display: flex; gap: 0.3rem; flex-wrap: wrap; }
    .badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500; }
    .badge--success { background: var(--success-bg); color: var(--success); }
    .badge--paused { background: var(--primary-bg); color: var(--primary-dark); }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-danger { background: var(--danger-bg); color: var(--danger); }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert { padding: 0.75rem; border-radius: 4px; margin-bottom: 1rem; }
    .alert-danger { background: var(--danger-bg); color: var(--danger); }
    .alert-success { background: var(--success-bg); color: var(--success); }
    .alert-error { padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger);
                   border-radius: 4px; font-size: 0.875rem; color: var(--danger); margin-top: 1rem; }
    .mt-4 { margin-top: 1.5rem; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
             background: var(--bg-card); border-radius: 4px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
             width: min(860px, 96vw); max-height: 92vh; display: flex; flex-direction: column; z-index: 101; }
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
    .form-control-sm { padding: 0.35rem 0.5rem; font-size: 0.82rem; }
    textarea.form-control { resize: vertical; }
    .section-title { display: flex; justify-content: space-between; align-items: center;
                     font-size: 0.85rem; font-weight: 700; color: var(--text-primary);
                     margin: 1.5rem 0 0.75rem; padding-bottom: 0.5rem; border-bottom: 2px solid var(--primary); }
    .lignes-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
    .lignes-table th { background: var(--bg-hover); padding: 0.5rem 0.6rem; font-size: 0.72rem; font-weight: 600;
 color: var(--text-secondary); border-bottom: 1px solid var(--border-light); }
    .lignes-table td { padding: 0.4rem; border-bottom: 1px solid var(--neutral-bg); vertical-align: middle; }
    .col-num { width: 110px; } .col-tva { width: 150px; } .col-del { width: 36px; } .col-article { width: 170px; }
    .text-right { text-align: right !important; }
    .btn-del { background: none; border: none; color: var(--danger); cursor: pointer; }
    .totaux { display: flex; justify-content: flex-end; margin-top: 1rem; padding: 0.75rem 1rem;
              background: var(--bg-hover); border-radius: 4px; font-size: 0.875rem; }

    @media (max-width: 760px) {
      .page-header { align-items: stretch; flex-direction: column; }
      .page-header .btn { width: 100%; }
      .card { padding: 1rem; overflow-x: auto; -webkit-overflow-scrolling: touch; }
      .data-table { min-width: 860px; }
      .modal { top: 8px; left: 8px; right: 8px; bottom: 8px; width: auto; max-height: none; transform: none; }
      .form-row { flex-direction: column; gap: 0.75rem; }
      .pagination { flex-wrap: wrap; }
    }
  `],
})
export class FacturesRecurrentesPage implements OnInit {
  devise = inject(DeviseService);
  private facturationApi = inject(FacturationApiService);
  private comptaApi = inject(ComptaApiService);
  private destroyRef = inject(DestroyRef);

  modeles = signal<FactureRecurrente[]>([]);
  detail = signal<FactureRecurrente | null>(null);
  total = signal(0);
  skip = signal(0);
  pageMessage = signal('');
  pageError = signal('');

  tiers = signal<Tiers[]>([]);
  tauxTVA = signal<TauxTVA[]>([]);
  articles = signal<Article[]>([]);

  showForm = signal(false);
  editing = signal<FactureRecurrente | null>(null);
  saving = signal(false);
  formError = signal('');

  readonly limit = 20;
  readonly periodicites = PERIODICITES;

  form = this.emptyForm();

  ngOnInit(): void {
    this.load();
    forkJoin({
      tiers: this.facturationApi.getTiers(0, 200),
      tva: this.comptaApi.getTauxTVA(),
      articles: this.facturationApi.getArticles({ limit: 200, actif: true }),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(({ tiers, tva, articles }) => {
        this.tiers.set(tiers.data);
        this.tauxTVA.set(tva);
        appliquerTvaParDefaut(this.form.lignes, tva);
        this.articles.set(articles.data);
      });
  }

  load(): void {
    this.facturationApi.getFacturesRecurrentes({ skip: this.skip(), limit: this.limit })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(r => { this.modeles.set(r.data); this.total.set(r.meta.total); });
  }

  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }

  periodiciteLabel(p: PeriodiciteRecurrence): string {
    return PERIODICITES.find(x => x.value === p)?.label ?? p;
  }

  isSoon(date: string): boolean {
    const d = new Date(date).getTime();
    return d - Date.now() <= 7 * 24 * 3600 * 1000;
  }

  get totalHT(): number {
    return this.form.lignes.reduce((s, l) => s + (l.quantite ?? 0) * (l.prix_unitaire_ht ?? 0), 0);
  }

  tiersOptions() { return this.tiers().map(t => ({ value: t.id, label: t.raison_sociale, sub: t.code })); }
  tvaOptions() { return this.tauxTVA().map(t => ({ value: t.id, label: t.libelle, sub: `${t.taux} %` })); }
  articleOptions() {
    return this.articles().filter(a => a.is_active)
      .map(a => ({ value: a.id, label: a.designation, sub: `${a.code} · ${this.devise.montant(a.prix_unitaire_ht)} HT` }));
  }

  onArticleSelected(i: number): void {
    const ligne = this.form.lignes[i];
    const article = this.articles().find(a => a.id === +ligne.article_id);
    if (!article) return;
    ligne.designation = article.designation;
    ligne.prix_unitaire_ht = Number(article.prix_unitaire_ht);
    ligne.taux_tva_id = article.taux_tva_id;
  }

  addLigne(): void {
    this.form.lignes.push({
      article_id: '', designation: '', quantite: 1, prix_unitaire_ht: 0,
      taux_tva_id: defaultTvaId(this.tauxTVA()),
    });
  }

  removeLigne(i: number): void { this.form.lignes.splice(i, 1); }

  openForm(m: FactureRecurrente | null): void {
    this.editing.set(m);
    this.formError.set('');
    this.pageMessage.set('');
    this.pageError.set('');
    if (m) {
      this.form = {
        libelle: m.libelle,
        tiers_id: m.tiers_id,
        periodicite: m.periodicite,
        jour_emission: m.jour_emission,
        echeance_jours: m.echeance_jours,
        date_debut: m.date_debut.slice(0, 10),
        date_fin: m.date_fin ? m.date_fin.slice(0, 10) : '',
        notes: m.notes ?? '',
        lignes: m.lignes.map(l => ({
          article_id: l.article_id ?? '',
          designation: l.designation,
          quantite: Number(l.quantite),
          prix_unitaire_ht: Number(l.prix_unitaire_ht),
          taux_tva_id: l.taux_tva_id,
        })),
      };
    } else {
      this.form = this.emptyForm();
    }
    this.showForm.set(true);
  }

  closeForm(): void { this.showForm.set(false); this.editing.set(null); }

  save(): void {
    if (!this.form.libelle.trim()) { this.formError.set('Le libellé est requis.'); return; }
    if (!this.form.tiers_id) { this.formError.set('Veuillez sélectionner un client.'); return; }
    if (this.form.jour_emission < 1 || this.form.jour_emission > 28) { this.formError.set("Le jour d'émission doit être compris entre 1 et 28."); return; }
    if (!this.form.date_debut) { this.formError.set('La date de début est requise.'); return; }
    if (this.form.date_fin && this.form.date_fin <= this.form.date_debut) { this.formError.set('La date de fin doit être postérieure à la date de début.'); return; }
    if (this.form.lignes.some(l => !l.designation.trim())) { this.formError.set('Chaque ligne doit avoir une désignation.'); return; }

    this.formError.set('');
    this.saving.set(true);

    const payload = {
      libelle: this.form.libelle.trim(),
      tiers_id: +this.form.tiers_id,
      periodicite: this.form.periodicite,
      jour_emission: +this.form.jour_emission,
      echeance_jours: +this.form.echeance_jours,
      date_debut: this.form.date_debut,
      date_fin: this.form.date_fin || undefined,
      notes: this.form.notes || undefined,
      lignes: this.form.lignes.map(l => ({
        designation: l.designation,
        quantite: l.quantite,
        prix_unitaire_ht: l.prix_unitaire_ht,
        taux_tva_id: +l.taux_tva_id,
        article_id: l.article_id ? +l.article_id : undefined,
      })),
    };

    const request$ = this.editing()
      ? this.facturationApi.updateFactureRecurrente(this.editing()!.id, payload)
      : this.facturationApi.createFactureRecurrente(payload);

    request$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.saving.set(false);
        this.pageMessage.set(this.editing() ? 'Modèle mis à jour.' : 'Modèle récurrent créé.');
        this.closeForm();
        this.load();
      },
      error: err => {
        this.saving.set(false);
        this.formError.set(getApiErrorMessage(err, 'Enregistrement impossible.'));
      },
    });
  }

  toggle(m: FactureRecurrente): void {
    const action = m.is_active ? 'mettre en pause' : 'réactiver';
    if (!confirm(`Voulez-vous ${action} « ${m.libelle} » ?`)) return;
    this.facturationApi.toggleFactureRecurrente(m.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: updated => {
          this.pageMessage.set(updated.is_active ? 'Modèle réactivé.' : 'Modèle mis en pause.');
          this.load();
        },
        error: err => this.pageError.set(getApiErrorMessage(err, 'Action impossible.')),
      });
  }

  generer(m: FactureRecurrente): void {
    if (!confirm(`Générer une facture maintenant depuis « ${m.libelle} » ?`)) return;
    this.facturationApi.genererFactureRecurrente(m.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: f => {
          this.pageMessage.set(`Facture ${f.numero} générée en brouillon.`);
          this.load();
          this.showDetail(m.id);
        },
        error: err => this.pageError.set(getApiErrorMessage(err, 'Génération impossible.')),
      });
  }

  showDetail(id: number): void {
    this.facturationApi.getFactureRecurrente(id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(m => this.detail.set(m));
  }

  remove(m: FactureRecurrente): void {
    if (!confirm(`Supprimer le modèle « ${m.libelle} » ? Les factures déjà générées seront conservées.`)) return;
    this.facturationApi.deleteFactureRecurrente(m.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => { this.pageMessage.set('Modèle supprimé.'); this.detail.set(null); this.load(); },
        error: err => this.pageError.set(getApiErrorMessage(err, 'Suppression impossible.')),
      });
  }

  private emptyForm() {
    return {
      libelle: '',
      tiers_id: '' as number | '',
      periodicite: 'MENSUELLE' as PeriodiciteRecurrence,
      jour_emission: 1,
      echeance_jours: 30,
      date_debut: new Date().toISOString().slice(0, 10),
      date_fin: '',
      notes: '',
      lignes: [{ article_id: '' as number | '', designation: '', quantite: 1, prix_unitaire_ht: 0, taux_tva_id: 0 }] as LigneRecForm[],
    };
  }
}
