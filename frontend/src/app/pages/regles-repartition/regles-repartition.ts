import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { DeviseService } from '../../shared/devise/devise.service';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { NgClass, DecimalPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { AuthService } from '../../services/auth.service';
import {
  AxeAnalytique,
  ExecutionRepartitionDetail,
  ExecutionRepartitionSummary,
  RegleRepartition,
  SectionAnalytique,
  SimulationRepartitionResult,
  TypeCleRepartition,
} from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

interface LigneForm {
  axe_id: number;
  section_id: number | null;
  pourcentage: number | null;
  poids: number | null;
}

@Component({
  selector: 'app-regles-repartition',
  standalone: true,
  imports: [MontantPipe, FormsModule, NgClass, DecimalPipe, DatePipe],
  template: `
    <div class="page-header">
      <div>
        <h1>Règles de répartition automatique</h1>
        <p class="subtitle">Paramétrez, simulez et exécutez les ventilations analytiques par lot</p>
      </div>
      @if (canWrite()) {
        <button class="btn btn-primary" (click)="openForm()">+ Nouvelle règle</button>
      }
    </div>

    @if (error()) { <div class="alert-error">{{ error() }}</div> }
    @if (success()) { <div class="alert-success">{{ success() }}</div> }

    <div class="card">
      @if (loading()) {
        <p class="empty">Chargement…</p>
      } @else if (regles().length === 0) {
        <p class="empty">Aucune règle de répartition. Créez une règle pour ventiler automatiquement vos charges.</p>
      } @else {
        <table class="table">
          <thead>
            <tr>
              <th>Libellé</th>
              <th>Type</th>
              <th>Préfixe compte</th>
              <th>Statut</th>
              <th>Lignes</th>
              @if (canWrite()) { <th>Actions</th> }
            </tr>
          </thead>
          <tbody>
            @for (r of regles(); track r.id) {
              <tr>
                <td>{{ r.libelle }}</td>
                <td>{{ typeLabel(r.type_cle) }}</td>
                <td class="mono">{{ r.compte_prefix || '6' }}</td>
                <td>
                  <span class="badge" [ngClass]="r.is_active ? 'badge--ok' : 'badge--off'">
                    {{ r.is_active ? 'Actif' : 'Inactif' }}
                  </span>
                </td>
                <td>{{ r.lignes.length }}</td>
                @if (canWrite()) {
                  <td class="actions">
                    <button class="btn btn-secondary btn-sm" (click)="edit(r)">Modifier</button>
                    <button class="btn btn-secondary btn-sm" (click)="openSimuler(r)">Simuler</button>
                    <button class="btn btn-secondary btn-sm" (click)="openHistorique(r)">Historique</button>
                    <button class="btn btn-secondary btn-sm" (click)="duplicate(r)">Dupliquer</button>
                    <button class="btn btn-secondary btn-sm" (click)="toggleActive(r)">
                      {{ r.is_active ? 'Désactiver' : 'Activer' }}
                    </button>
                    <button class="btn btn-secondary btn-sm" (click)="remove(r)">Supprimer</button>
                  </td>
                }
              </tr>
            }
          </tbody>
        </table>
      }
    </div>

    @if (showForm()) {
      <div class="modal-backdrop" (click)="closeForm()"></div>
      <div class="modal modal--wide">
        <h2>{{ editId() ? 'Modifier' : 'Nouvelle' }} règle</h2>
        <div class="form-group">
          <label>Libellé *</label>
          <input class="form-control" [(ngModel)]="form.libelle" />
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>Type de clé *</label>
            <select class="form-control" [(ngModel)]="form.type_cle">
              <option value="FIXE">Clé fixe (%)</option>
              <option value="PROPORTIONNEL_SECTION">Proportionnel par section</option>
            </select>
          </div>
          <div class="form-group">
            <label>Préfixe compte</label>
            <input class="form-control" [(ngModel)]="form.compte_prefix" placeholder="6" />
          </div>
        </div>
        <div class="form-group">
          <label>Axe cible (filtre optionnel)</label>
          <select class="form-control" [(ngModel)]="form.axe_cible_id">
            <option [ngValue]="null">— Tous —</option>
            @for (a of axes(); track a.id) {
              <option [ngValue]="a.id">{{ a.code }} — {{ a.libelle }}</option>
            }
          </select>
        </div>

        <h3>Lignes de ventilation</h3>
        @if (form.type_cle === 'FIXE') {
          <p class="hint" [class.hint--warn]="!sommeFixeOk()">
            Somme des pourcentages : {{ sommePourcentages() | number:'1.0-2' }} % (100 % requis)
          </p>
        }
        @for (ligne of form.lignes; track $index; let i = $index) {
          <div class="ligne-row">
            <select class="form-control" [(ngModel)]="ligne.axe_id">
              @for (a of axes(); track a.id) {
                <option [ngValue]="a.id">{{ a.code }}</option>
              }
            </select>
            <select class="form-control" [(ngModel)]="ligne.section_id">
              <option [ngValue]="null">— Section —</option>
              @for (s of sectionsForAxe(ligne.axe_id); track s.id) {
                <option [ngValue]="s.id">{{ s.code }}</option>
              }
            </select>
            @if (form.type_cle === 'FIXE') {
              <input class="form-control" type="number" min="0" max="100" step="0.01"
                     [(ngModel)]="ligne.pourcentage" placeholder="%" />
            } @else {
              <input class="form-control" type="number" min="0" step="0.01"
                     [(ngModel)]="ligne.poids" placeholder="Poids" />
            }
            <button class="btn btn-secondary btn-sm" type="button" (click)="removeLigne(i)" [disabled]="form.lignes.length <= 1">×</button>
          </div>
        }
        <button class="btn btn-secondary btn-sm" type="button" (click)="addLigne()">+ Ligne</button>

        <div class="modal-actions">
          <button class="btn btn-secondary" (click)="closeForm()">Annuler</button>
          <button class="btn btn-primary" (click)="save()" [disabled]="saving() || !formValid()">Enregistrer</button>
        </div>
      </div>
    }

    @if (showSimuler()) {
      <div class="modal-backdrop" (click)="closeSimuler()"></div>
      <div class="modal modal--wide">
        <h2>Simuler — {{ simulerRegle()?.libelle }}</h2>
        <button type="button" class="modal-x" (click)="closeSimuler()" aria-label="Fermer">✕</button>
        <div class="form-row">
          <div class="form-group">
            <label>Date début</label>
            <input class="form-control" type="date" [(ngModel)]="periode.date_debut" />
          </div>
          <div class="form-group">
            <label>Date fin</label>
            <input class="form-control" type="date" [(ngModel)]="periode.date_fin" />
          </div>
        </div>
        <button class="btn btn-primary" (click)="runSimuler()" [disabled]="simulating()">
          {{ simulating() ? 'Simulation…' : 'Lancer simulation' }}
        </button>

        @if (simResult()) {
          <div class="stats">
            <span>{{ simResult()!.nb_traitees }} traitée(s)</span>
            <span>{{ simResult()!.nb_ignorees }} ignorée(s)</span>
            <span>Total {{ simResult()!.montant_total | montant }}</span>
          </div>
          @if (simResult()!.warnings.length) {
            <div class="alert-warn">
              @for (w of simResult()!.warnings; track w) { <div>{{ w }}</div> }
            </div>
          }
          @if (activePreviews().length === 0) {
            <p class="empty">Aucune écriture éligible sur la période.</p>
          } @else {
            <table class="table table--compact">
              <thead>
                <tr><th>Réf.</th><th>Libellé</th><th>Montant</th><th>Ventilation</th></tr>
              </thead>
              <tbody>
                @for (p of activePreviews(); track p.ecriture_id) {
                  <tr>
                    <td class="mono">{{ p.reference }}</td>
                    <td>{{ p.libelle }}</td>
                    <td>{{ p.montant | montant }}</td>
                    <td>
                      @for (l of p.lignes; track l.axe_id) {
                        <div class="ventil-line">
                          {{ l.axe_code || l.axe_id }}@if (l.section_code) { / {{ l.section_code }} }
                          : {{ l.pourcentage | number:'1.0-2' }} % → {{ l.montant_reparti | montant }}
                        </div>
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
            <div class="modal-actions">
              <button class="btn btn-secondary" (click)="exportSimulationCsv()">Export CSV</button>
              <button class="btn btn-primary" (click)="confirmExecute()">Confirmer exécution</button>
            </div>
          }
        }
        <div class="modal-actions">
          <button class="btn btn-secondary" (click)="closeSimuler()">Fermer</button>
        </div>
      </div>
    }

    @if (showHistorique()) {
      <div class="modal-backdrop" (click)="closeHistorique()"></div>
      <div class="modal modal--wide">
        <h2>Historique — {{ historiqueRegle()?.libelle }}</h2>
        @if (histLoading()) {
          <p class="empty">Chargement…</p>
        } @else if (executions().length === 0) {
          <p class="empty">Aucune exécution enregistrée.</p>
        } @else {
          <table class="table table--compact">
            <thead>
              <tr><th>Date</th><th>Mode</th><th>Traitées</th><th>Ignorées</th><th>Montant</th><th></th></tr>
            </thead>
            <tbody>
              @for (e of executions(); track e.id) {
                <tr>
                  <td>{{ e.executed_at | date:'short' }}</td>
                  <td>{{ e.mode }}</td>
                  <td>{{ e.nb_traitees }}</td>
                  <td>{{ e.nb_ignorees }}</td>
                  <td>{{ e.montant_total | montant }}</td>
                  <td><button class="btn btn-secondary btn-sm" (click)="loadExecutionDetail(e.id)">Détail</button></td>
                </tr>
              }
            </tbody>
          </table>
        }
        @if (executionDetail()) {
          <h3>Détail exécution #{{ executionDetail()!.id }}</h3>
          <table class="table table--compact">
            <thead><tr><th>Écriture</th><th>Montant</th><th>Répartition</th></tr></thead>
            <tbody>
              @for (l of executionDetail()!.lignes; track l.ecriture_source_id) {
                <tr>
                  <td class="mono">#{{ l.ecriture_source_id }}</td>
                  <td>{{ l.montant_source | montant }}</td>
                  <td>
                    @if (l.repartition_id) {
                      <span class="badge badge--ok">Répartition #{{ l.repartition_id }}</span>
                    } @else {
                      —
                    }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        }
        <div class="modal-actions">
          <button class="btn btn-secondary" (click)="closeHistorique()">Fermer</button>
        </div>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); margin-bottom: 1rem; }
    .form-control { border: 1px solid var(--border-color); border-radius: 4px; padding: 0.5rem 0.65rem; width: 100%; box-sizing: border-box; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }
    .form-group label { display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 0.3rem; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.65rem; border-bottom: 1px solid var(--neutral-bg); text-align: left; vertical-align: top; }
    .table--compact { font-size: 0.8rem; }
    .mono { font-family: monospace; }
    .badge { padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--ok { background: var(--success-bg); color: var(--success); }
    .badge--off { background: var(--neutral-bg); color: var(--text-secondary); }
    .actions { display: flex; flex-wrap: wrap; gap: 0.35rem; }
    .btn { padding: 0.45rem 0.9rem; border-radius: 4px; border: none; cursor: pointer; }
    .btn-sm { padding: 0.3rem 0.6rem; font-size: 0.78rem; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn:disabled { opacity: 0.6; cursor: not-allowed; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.4); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%,-50%); background: var(--bg-card); padding: 1.5rem; border-radius: 4px; z-index: 101; width: min(420px,94vw); max-height: 90vh; overflow-y: auto; display: flex; flex-direction: column; gap: 0.75rem; }
    .modal--wide { width: min(920px,96vw); }
    .modal-x { position: absolute; top: 0.6rem; right: 0.8rem; border: none; background: transparent; font-size: 1.1rem; cursor: pointer; color: var(--text-secondary); }
    .modal-actions { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 0.5rem; flex-wrap: wrap; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); color: var(--danger); border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--success-bg); color: var(--success); border-radius: 4px; }
    .alert-warn { padding: 0.75rem; background: var(--primary-bg); color: var(--primary-dark); border-radius: 4px; font-size: 0.85rem; }
    .empty { text-align: center; color: var(--text-secondary); padding: 1.5rem; }
    .hint { font-size: 0.82rem; color: #059669; margin: 0; }
    .hint--warn { color: var(--primary-dark); }
    .ligne-row { display: grid; grid-template-columns: 1fr 1fr 100px 36px; gap: 0.5rem; margin-bottom: 0.5rem; align-items: center; }
    .stats { display: flex; gap: 1rem; font-size: 0.85rem; color: var(--text-primary); flex-wrap: wrap; }
    .ventil-line { font-size: 0.78rem; color: var(--text-secondary); }
    h3 { margin: 0.5rem 0 0; font-size: 0.95rem; }
  `],
})
export class ReglesRepartitionPage implements OnInit {
  devise = inject(DeviseService);
  private comptaApi = inject(ComptaApiService);
  private auth = inject(AuthService);

  regles = signal<RegleRepartition[]>([]);
  axes = signal<AxeAnalytique[]>([]);
  sections = signal<SectionAnalytique[]>([]);
  loading = signal(false);
  saving = signal(false);
  showForm = signal(false);
  editId = signal<number | null>(null);
  error = signal('');
  success = signal('');

  showSimuler = signal(false);
  simulerRegle = signal<RegleRepartition | null>(null);
  simulating = signal(false);
  simResult = signal<SimulationRepartitionResult | null>(null);
  periode = { date_debut: '2026-01-01', date_fin: '2026-12-31' };

  showHistorique = signal(false);
  historiqueRegle = signal<RegleRepartition | null>(null);
  histLoading = signal(false);
  executions = signal<ExecutionRepartitionSummary[]>([]);
  executionDetail = signal<ExecutionRepartitionDetail | null>(null);

  form = {
    libelle: '',
    type_cle: 'FIXE' as TypeCleRepartition,
    axe_cible_id: null as number | null,
    compte_prefix: '6',
    is_active: true,
    lignes: [] as LigneForm[],
  };

  canWrite = computed(() => {
    const u = this.auth.user();
    return u?.role === 'admin' || (u?.permissions?.includes('analytique.write') ?? false);
  });

  sommePourcentages = computed(() =>
    this.form.lignes.reduce((s, l) => s + (Number(l.pourcentage) || 0), 0),
  );

  sommeFixeOk = computed(() => Math.abs(this.sommePourcentages() - 100) < 0.01);

  activePreviews = computed(() =>
    (this.simResult()?.previews ?? []).filter(p => !p.skipped),
  );

  ngOnInit(): void {
    this.comptaApi.getAxes().subscribe((a: any) => this.axes.set(a));
    this.comptaApi.getSections(0, 500).subscribe(r => this.sections.set(r.data));
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.comptaApi.getReglesRepartition(0, 200).subscribe({
      next: (r: any) => { this.regles.set(r.data); this.loading.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.loading.set(false); },
    });
  }

  typeLabel(t: TypeCleRepartition): string {
    return t === 'FIXE' ? 'Fixe (%)' : 'Proportionnel';
  }

  sectionsForAxe(axeId: number): SectionAnalytique[] {
    return this.sections().filter(s => s.axe_id === axeId && s.is_active);
  }

  formValid(): boolean {
    if (!this.form.libelle.trim() || this.form.lignes.length === 0) return false;
    if (this.form.type_cle === 'FIXE' && !this.sommeFixeOk()) return false;
    return true;
  }

  openForm(): void {
    this.editId.set(null);
    const axeId = this.axes()[0]?.id ?? 0;
    this.form = {
      libelle: '',
      type_cle: 'FIXE',
      axe_cible_id: null,
      compte_prefix: '6',
      is_active: true,
      lignes: [{ axe_id: axeId, section_id: null, pourcentage: 70, poids: null }],
    };
    this.showForm.set(true);
  }

  edit(r: RegleRepartition): void {
    this.editId.set(r.id);
    this.form = {
      libelle: r.libelle,
      type_cle: r.type_cle,
      axe_cible_id: r.axe_cible_id ?? null,
      compte_prefix: r.compte_prefix ?? '6',
      is_active: r.is_active,
      lignes: r.lignes.map(l => ({
        axe_id: l.axe_id,
        section_id: l.section_id ?? null,
        pourcentage: l.pourcentage ?? null,
        poids: l.poids ?? null,
      })),
    };
    this.showForm.set(true);
  }

  closeForm(): void { this.showForm.set(false); }

  addLigne(): void {
    const axeId = this.axes()[0]?.id ?? 0;
    this.form.lignes.push({ axe_id: axeId, section_id: null, pourcentage: 0, poids: 1 });
  }

  removeLigne(i: number): void {
    this.form.lignes.splice(i, 1);
  }

  save(): void {
    this.saving.set(true);
    this.error.set('');
    const payload = {
      libelle: this.form.libelle.trim(),
      type_cle: this.form.type_cle,
      axe_cible_id: this.form.axe_cible_id,
      compte_prefix: this.form.compte_prefix || '6',
      is_active: this.form.is_active,
      lignes: this.form.lignes.map(l => ({
        axe_id: l.axe_id,
        section_id: l.section_id,
        pourcentage: this.form.type_cle === 'FIXE' ? l.pourcentage : null,
        poids: this.form.type_cle === 'PROPORTIONNEL_SECTION' ? l.poids : null,
      })),
    };
    const id = this.editId();
    const obs = id
      ? this.comptaApi.updateRegleRepartition(id, payload)
      : this.comptaApi.createRegleRepartition(payload);
    obs.subscribe({
      next: () => {
        this.load();
        this.closeForm();
        this.saving.set(false);
        this.success.set('Règle enregistrée.');
      },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.saving.set(false); },
    });
  }

  remove(r: RegleRepartition): void {
    if (!confirm(`Supprimer la règle « ${r.libelle} » ?`)) return;
    this.comptaApi.deleteRegleRepartition(r.id).subscribe({
      next: () => { this.load(); this.success.set('Règle supprimée.'); },
      error: (err: any) => this.error.set(getApiErrorMessage(err)),
    });
  }

  duplicate(r: RegleRepartition): void {
    this.comptaApi.duplicateRegleRepartition(r.id).subscribe({
      next: () => { this.load(); this.success.set('Règle dupliquée.'); },
      error: (err: any) => this.error.set(getApiErrorMessage(err)),
    });
  }

  toggleActive(r: RegleRepartition): void {
    this.comptaApi.updateRegleRepartition(r.id, { is_active: !r.is_active }).subscribe({
      next: () => this.load(),
      error: (err: any) => this.error.set(getApiErrorMessage(err)),
    });
  }

  openSimuler(r: RegleRepartition): void {
    this.simulerRegle.set(r);
    this.simResult.set(null);
    this.showSimuler.set(true);
  }

  closeSimuler(): void { this.showSimuler.set(false); }

  private periodeParams() {
    return {
      date_debut: this.periode.date_debut ? `${this.periode.date_debut}T00:00:00` : null,
      date_fin: this.periode.date_fin ? `${this.periode.date_fin}T23:59:59` : null,
    };
  }

  runSimuler(): void {
    const r = this.simulerRegle();
    if (!r) return;
    this.simulating.set(true);
    this.comptaApi.simulerRepartition(r.id, this.periodeParams()).subscribe({
      next: (res: any) => { this.simResult.set(res); this.simulating.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.simulating.set(false); },
    });
  }

  confirmExecute(): void {
    const r = this.simulerRegle();
    const res = this.simResult();
    if (!r || !res) return;
    const total = Number(res.montant_total).toFixed(2);
    const msg = res.nb_traitees > 50
      ? `Plus de 50 écritures (${res.nb_traitees}). Confirmer l'exécution ?`
      : `Exécuter la répartition sur ${res.nb_traitees} écriture(s) pour ${this.devise.montant(total)} ?`;
    if (!confirm(msg)) return;
    if (res.nb_traitees > 50 && !confirm('Dernière confirmation : cette action est irréversible.')) return;
    this.comptaApi.executerRepartition(r.id, this.periodeParams()).subscribe({
      next: (exec: any) => {
        this.success.set(`Exécution #${exec.execution_id} terminée — ${exec.nb_traitees} écriture(s) ventilée(s).`);
        this.closeSimuler();
        this.load();
      },
      error: (err: any) => this.error.set(getApiErrorMessage(err)),
    });
  }

  openHistorique(r: RegleRepartition): void {
    this.historiqueRegle.set(r);
    this.executionDetail.set(null);
    this.showHistorique.set(true);
    this.histLoading.set(true);
    this.comptaApi.getExecutionsRepartition(r.id).subscribe({
      next: (res: any) => { this.executions.set(res.data); this.histLoading.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.histLoading.set(false); },
    });
  }

  closeHistorique(): void { this.showHistorique.set(false); }

  loadExecutionDetail(id: number): void {
    this.comptaApi.getExecutionDetail(id).subscribe({
      next: (d: any) => this.executionDetail.set(d),
      error: (err: any) => this.error.set(getApiErrorMessage(err)),
    });
  }

  exportSimulationCsv(): void {
    const res = this.simResult();
    if (!res) return;
    const rows = ['reference;libelle;montant;axe;section;pourcentage;montant_reparti'];
    for (const p of this.activePreviews()) {
      for (const l of p.lignes) {
        rows.push([
          p.reference,
          `"${(p.libelle || '').replace(/"/g, '""')}"`,
          p.montant.toFixed(2),
          l.axe_code || String(l.axe_id),
          l.section_code || '',
          l.pourcentage.toFixed(2),
          l.montant_reparti.toFixed(2),
        ].join(';'));
      }
    }
    const blob = new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `simulation-repartition-${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }
}
