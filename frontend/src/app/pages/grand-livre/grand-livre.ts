import { Component, OnInit, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { EcritureGL, Journal, CompteGeneral } from '../../models';
import { SearchableSelectComponent } from '../../components/ui/searchable-select';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-grand-livre',
  standalone: true,
  imports: [MontantPipe, ReactiveFormsModule, DatePipe, FormsModule, SearchableSelectComponent],
  template: `
    <div class="page-header">
      <h1>Grand Livre</h1>
      <button class="btn btn-primary" (click)="toggleForm()">
        {{ showForm() ? 'Fermer' : '+ Nouvelle écriture' }}
      </button>
    </div>

    @if (showForm()) {
      <div class="card mb-4">
        <h2 class="card-title">{{ editingId() ? "Modifier l'écriture " + editingRef() : 'Nouvelle écriture comptable' }}</h2>
        <form [formGroup]="form" (ngSubmit)="submit()">
          <div class="form-row">
            <div class="form-group">
              <label>Date</label>
              <input type="date" formControlName="date_ecriture" class="form-control" />
            </div>
            <div class="form-group">
              <label>Journal</label>
              <select formControlName="journal_id" class="form-control">
                @for (j of journaux(); track j.id) {
                  <option [value]="j.id">{{ j.code }} — {{ j.libelle }}</option>
                }
              </select>
            </div>
          </div>
          <div class="form-group">
            <label>Libellé</label>
            <input type="text" formControlName="libelle" class="form-control" placeholder="Description de l'écriture" />
          </div>

          <div class="lignes-section">
            <h3>Lignes d'écriture</h3>
            <div formArrayName="lignes">
              @for (lg of lignesArray.controls; track $index; let i = $index) {
                <div [formGroupName]="i" class="ligne-ecriture">
                  <app-searchable-select
                    class="compte-select"
                    [options]="compteOptions()"
                    [allowClear]="false"
                    placeholder="— Compte —"
                    [ngModel]="lignesArray.at(i).get('compte_id')?.value"
                    [ngModelOptions]="{ standalone: true }"
                    (valueChange)="setLigneCompte(i, $event)"
                  />
                  <input type="number" formControlName="debit" class="form-control montant-input" placeholder="Débit" min="0" step="0.01" />
                  <input type="number" formControlName="credit" class="form-control montant-input" placeholder="Crédit" min="0" step="0.01" />
                  <button type="button" class="btn btn-danger btn-sm" (click)="removeLigne(i)" [disabled]="lignesArray.length <= 2">✕</button>
                </div>
              }
            </div>
            <div class="equilibre" [class.equilibre--ok]="isEquilibre()" [class.equilibre--nok]="!isEquilibre()">
              Débit: {{ totalDebit() | montant }} — Crédit: {{ totalCredit() | montant }}
              {{ isEquilibre() ? '✓ Équilibré' : '⚠ Non équilibré' }}
            </div>
            <button type="button" class="btn btn-secondary btn-sm mt-2" (click)="addLigne()">+ Ajouter une ligne</button>
          </div>

          @if (error()) { <div class="alert alert-danger">{{ error() }}</div> }
          <button type="submit" class="btn btn-primary" [disabled]="form.invalid || !isEquilibre() || submitting()">
            {{ submitting() ? 'Enregistrement…' : (editingId() ? 'Enregistrer les modifications' : "Enregistrer l'écriture") }}
          </button>
        </form>
      </div>
    }

    @if (message()) { <div class="alert alert-success">{{ message() }}</div> }
    @if (listError()) { <div class="alert alert-danger">{{ listError() }}</div> }

    <div class="card">
      <div class="filter-bar">
        <select class="form-control" [value]="journalFilter() ?? ''" (change)="onJournalFilter($event)">
          <option value="">Tous les journaux</option>
          @for (j of journaux(); track j.id) {
            <option [value]="j.id" [selected]="journalFilter() === j.id">{{ j.code }}</option>
          }
        </select>
      </div>
      <table class="table">
        <thead>
          <tr>
            <th>Référence</th><th>Date</th><th>Journal</th><th>Libellé</th>
            <th class="text-right">Débit</th><th class="text-right">Crédit</th>
            <th>Statut</th><th class="text-right">Actions</th>
          </tr>
        </thead>
        <tbody>
          @for (e of ecritures(); track e.id) {
            <tr (click)="toggleDetail(e.id)" style="cursor:pointer">
              <td class="mono">{{ e.reference }}</td>
              <td>{{ e.date_ecriture | date:'dd/MM/yyyy' }}</td>
              <td>{{ e.journal?.code }}</td>
              <td>{{ e.libelle }}</td>
              <td class="text-right">{{ totalLignesDebit(e) | montant:false }}</td>
              <td class="text-right">{{ totalLignesCredit(e) | montant:false }}</td>
              <td>
                @if (e.annulee_par) {
                  <span class="badge badge--muted" [attr.title]="'Annulée par ' + e.annulee_par">Annulée</span>
                } @else if (e.est_annulation) {
                  <span class="badge badge--muted" title="Contre-passation">Annulation</span>
                } @else {
                  <span class="badge" [class.badge--danger]="e.is_locked" [class.badge--success]="!e.is_locked">
                    {{ e.is_locked ? 'Verrouillée' : 'Active' }}
                  </span>
                }
              </td>
              <td class="text-right actions" (click)="$event.stopPropagation()">
                @if (e.origine) {
                  <span class="badge badge--muted" [attr.title]="'Pour la corriger, modifiez ou annulez le document d\'origine.'">Générée par {{ e.origine }}</span>
                } @else if (!e.is_locked && !e.annulee_par && !e.est_annulation) {
                  <button type="button" class="btn btn-secondary btn-sm" (click)="startEdit(e)">Modifier</button>
                  <button type="button" class="btn btn-secondary btn-sm" (click)="annuler(e)">Annuler</button>
                  <button type="button" class="btn btn-danger btn-sm" (click)="supprimer(e)">Supprimer</button>
                }
              </td>
            </tr>
            @if (selectedId() === e.id) {
              <tr class="detail-row">
                <td colspan="8">
                  <table class="table table--nested">
                    <thead><tr><th>Compte</th><th class="text-right">Débit</th><th class="text-right">Crédit</th></tr></thead>
                    <tbody>
                      @for (l of e.lignes; track l.id) {
                        <tr>
                          <td>{{ l.compte?.numero }} — {{ l.compte?.libelle }}</td>
                          <td class="text-right">{{ l.debit | montant:false }}</td>
                          <td class="text-right">{{ l.credit | montant:false }}</td>
                        </tr>
                      }
                    </tbody>
                  </table>
                </td>
              </tr>
            }
          }
        </tbody>
      </table>
      <div class="pagination">
        <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
        <span>Page {{ currentPage() }}</span>
        <button class="btn btn-secondary" [disabled]="ecritures().length < limit" (click)="nextPage()">Suivant →</button>
      </div>
    </div>
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 1rem; min-width: 0; }
    .card-title { font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
    .form-group { margin-bottom: 1rem; }
    .form-group label { display: block; font-size: 0.875rem; font-weight: 500; margin-bottom: 0.25rem; }
    .form-control { width: 100%; padding: 0.5rem 0.75rem; border: 1px solid var(--border-color); border-radius: 4px; font-size: 0.875rem; }
    .lignes-section { background: var(--bg-hover); border-radius: 4px; padding: 1rem; margin-bottom: 1rem; }
    .lignes-section h3 { font-size: 0.9rem; font-weight: 600; margin-bottom: 0.75rem; }
    .ligne-ecriture { display: grid; grid-template-columns: minmax(0, 1fr) 120px 120px 40px; gap: 0.5rem; margin-bottom: 0.5rem; align-items: center; }
    .compte-select { font-size: 0.8rem; }
    .montant-input { text-align: right; }
    .equilibre { font-size: 0.85rem; padding: 0.5rem; border-radius: 4px; margin-top: 0.5rem; }
    .equilibre--ok { background: var(--success-bg); color: var(--success); }
    .equilibre--nok { background: var(--danger-bg); color: var(--danger); }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.75rem; text-align: left; border-bottom: 1px solid var(--neutral-bg); }
    .table th { font-weight: 600; color: var(--text-secondary); font-size: 0.75rem; }
    .table--nested { background: var(--bg-hover); margin: 0.5rem 0; }
    .text-right { text-align: right; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500; }
    .badge--success { background: var(--success-bg); color: var(--success); }
    .badge--danger { background: var(--danger-bg); color: var(--danger); }
    .badge--muted { background: var(--border-light); color: var(--text-secondary); }
    .detail-row { background: var(--bg-hover); }
    .filter-bar { margin-bottom: 1rem; display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .actions { white-space: nowrap; }
    .actions .btn { margin-left: 0.25rem; }
    .btn-danger { background: var(--danger); color: var(--on-primary); padding: 0.25rem 0.5rem; }
    .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.75rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .alert { padding: 0.75rem 1rem; border-radius: 4px; margin-bottom: 1rem; }
    .alert-danger { background: var(--danger-bg); color: var(--danger); }
    .mb-4 { margin-bottom: 1.5rem; }
    .mt-2 { margin-top: 0.5rem; }

    @media (max-width: 760px) {
      .page-header {
        align-items: stretch;
        flex-direction: column;
      }

      .card {
        padding: 1rem;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }

      .form-row,
      .ligne-ecriture {
        grid-template-columns: 1fr;
      }

      .ligne-ecriture {
        padding-bottom: 0.75rem;
        border-bottom: 1px solid var(--border-light);
      }

      .ligne-ecriture .btn-danger {
        width: 100%;
      }

      .filter-bar,
      .filter-bar .form-control,
      .page-header .btn,
      form > .btn-primary {
        width: 100%;
      }

      .table {
        min-width: 760px;
      }

      .table--nested {
        min-width: 520px;
      }

      .pagination {
        flex-wrap: wrap;
      }

      .pagination .btn {
        flex: 1 1 140px;
      }
    }
  `],
})
export class GrandLivrePage implements OnInit {
  private comptaApi = inject(ComptaApiService);
  private fb = inject(FormBuilder);

  ecritures = signal<EcritureGL[]>([]);
  journaux = signal<Journal[]>([]);
  comptes = signal<CompteGeneral[]>([]);
  showForm = signal(false);
  submitting = signal(false);
  error = signal('');
  message = signal('');
  listError = signal('');
  editingId = signal<number | null>(null);
  editingRef = signal('');
  selectedId = signal<number | null>(null);
  skip = signal(0);
  journalFilter = signal<number | null>(null);
  readonly limit = 20;

  form = this.fb.group({
    date_ecriture: ['', Validators.required],
    libelle: ['', Validators.required],
    journal_id: [null as number | null, Validators.required],
    lignes: this.fb.array([this.newLigne(), this.newLigne()]),
  });

  get lignesArray() { return this.form.get('lignes') as FormArray; }
  compteOptions = signal<{ value: number; label: string; sub: string }[]>([]);

  newLigne() {
    return this.fb.group({ compte_id: [null as number | null, Validators.required], debit: [0], credit: [0] });
  }

  ngOnInit(): void {
    this.comptaApi.getJournaux().subscribe(j => this.journaux.set(j));
    this.comptaApi.getComptesGeneraux({ limit: 500 }).subscribe(r => {
      this.comptes.set(r.data);
      this.compteOptions.set(r.data.map(c => ({
        value: c.id,
        label: `${c.numero} — ${c.libelle}`,
        sub: c.type,
      })));
    });
    this.load();
  }

  load(): void {
    this.comptaApi.getEcrituresGL(this.skip(), this.limit, this.journalFilter() ?? undefined)
      .subscribe(r => this.ecritures.set(r.data));
  }

  addLigne(): void { this.lignesArray.push(this.newLigne()); }
  removeLigne(i: number): void { this.lignesArray.removeAt(i); }
  setLigneCompte(i: number, value: string | number | null): void {
    this.lignesArray.at(i).get('compte_id')?.setValue(value ? Number(value) : null);
  }

  totalDebit(): number { return this.lignesArray.value.reduce((s: number, l: any) => s + (Number(l.debit) || 0), 0); }
  totalCredit(): number { return this.lignesArray.value.reduce((s: number, l: any) => s + (Number(l.credit) || 0), 0); }
  isEquilibre(): boolean { return Math.abs(this.totalDebit() - this.totalCredit()) < 0.01 && this.totalDebit() > 0; }

  totalLignesDebit(e: EcritureGL): number { return e.lignes.reduce((s, l) => s + Number(l.debit), 0); }
  totalLignesCredit(e: EcritureGL): number { return e.lignes.reduce((s, l) => s + Number(l.credit), 0); }

  toggleForm(): void {
    this.showForm.update(v => !v);
    if (!this.showForm()) this.resetForm();
    else if (!this.form.value.date_ecriture) this.form.patchValue({ date_ecriture: new Date().toISOString().slice(0, 10) });
  }

  private resetForm(): void {
    this.form.reset();
    while (this.lignesArray.length > 2) this.lignesArray.removeAt(this.lignesArray.length - 1);
    this.lignesArray.controls.forEach(c => c.reset({ compte_id: null, debit: 0, credit: 0 }));
    this.editingId.set(null);
    this.editingRef.set('');
    this.error.set('');
  }

  startEdit(e: EcritureGL): void {
    this.message.set('');
    this.listError.set('');
    this.resetForm();
    while (this.lignesArray.length < e.lignes.length) this.addLigne();
    this.form.patchValue({
      date_ecriture: e.date_ecriture.slice(0, 10),
      libelle: e.libelle,
      journal_id: e.journal_id,
    });
    e.lignes.forEach((l, i) => this.lignesArray.at(i).patchValue({
      compte_id: l.compte_id, debit: Number(l.debit), credit: Number(l.credit),
    }));
    this.editingId.set(e.id);
    this.editingRef.set(e.reference);
    this.showForm.set(true);
    if (typeof window !== 'undefined') window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  annuler(e: EcritureGL): void {
    if (!confirm(`Annuler l'écriture ${e.reference} ? Une écriture inverse sera créée, l'original est conservé.`)) return;
    this.listError.set(''); this.message.set('');
    this.comptaApi.annulerEcritureGL(e.id).subscribe({
      next: n => { this.message.set(`Écriture annulée par contre-passation (${n.reference}).`); this.skip.set(0); this.load(); },
      error: err => this.listError.set(getApiErrorMessage(err, "Impossible d'annuler l'écriture.")),
    });
  }

  supprimer(e: EcritureGL): void {
    if (!confirm(`Supprimer définitivement l'écriture ${e.reference} ?`)) return;
    this.listError.set(''); this.message.set('');
    this.comptaApi.deleteEcritureGL(e.id).subscribe({
      next: () => { this.message.set(`Écriture ${e.reference} supprimée.`); this.load(); },
      error: err => this.listError.set(getApiErrorMessage(err, "Impossible de supprimer l'écriture.")),
    });
  }

  toggleDetail(id: number): void {
    this.selectedId.update(current => current === id ? null : id);
  }

  onJournalFilter(event: Event): void {
    const val = (event.target as HTMLSelectElement).value;
    this.journalFilter.set(val ? Number(val) : null);
    this.skip.set(0);
    this.load();
  }

  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }
  currentPage(): number { return Math.floor(this.skip() / this.limit) + 1; }

  submit(): void {
    if (this.form.invalid || !this.isEquilibre()) return;
    this.submitting.set(true);
    this.error.set('');
    const v = this.form.value;
    const payload = {
      date_ecriture: new Date(v.date_ecriture!).toISOString(),
      libelle: v.libelle!,
      journal_id: Number(v.journal_id),
      lignes: (v.lignes as any[]).map(l => ({
        compte_id: Number(l.compte_id),
        debit: Number(l.debit) || 0,
        credit: Number(l.credit) || 0,
      })),
    };
    const id = this.editingId();
    const requete = id ? this.comptaApi.updateEcritureGL(id, payload) : this.comptaApi.createEcritureGL(payload);
    requete.subscribe({
      next: e => {
        this.message.set(id ? `Écriture ${e.reference} modifiée.` : `Écriture ${e.reference} enregistrée.`);
        this.showForm.set(false);
        this.resetForm();
        this.journalFilter.set(null);
        this.skip.set(0);
        this.load();
        this.submitting.set(false);
      },
      error: err => { this.error.set(getApiErrorMessage(err, "Impossible d'enregistrer l'écriture.")); this.submitting.set(false); },
    });
  }
}
