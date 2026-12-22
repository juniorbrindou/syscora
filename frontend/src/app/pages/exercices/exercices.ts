import { Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { DatePipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { AuthService } from '../../services/auth.service';
import { ExerciceComptable, PreviewCloture } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

type WizardStep = 1 | 2 | 3;

@Component({
  selector: 'app-exercices',
  standalone: true,
  imports: [MontantPipe, FormsModule, DatePipe, NgClass],
  template: `
    <div class="page-header">
      <div>
        <h1>Exercices comptables</h1>
        <p class="subtitle">Création, suivi et clôture des exercices</p>
      </div>
      @if (canWrite()) {
        <button class="btn btn-primary" (click)="showForm.update(v => !v)">
          {{ showForm() ? 'Fermer le formulaire' : '+ Créer un exercice' }}
        </button>
      }
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }
    @if (success()) {
      <div class="alert-success">{{ success() }}</div>
    }

    @if (showForm() && canWrite()) {
      <div class="card mb-4">
        <h2 class="card-title">Créer un exercice</h2>
        <div class="form-grid">
          <div class="form-group">
            <label>Année</label>
            <input class="form-control" type="number" [(ngModel)]="form.annee" (ngModelChange)="onAnneeChange($event)" />
          </div>
          <div class="form-group">
            <label>Date début</label>
            <input class="form-control" type="date" [(ngModel)]="form.date_debut" />
          </div>
          <div class="form-group">
            <label>Date fin</label>
            <input class="form-control" type="date" [(ngModel)]="form.date_fin" />
          </div>
        </div>
        <button class="btn btn-primary" (click)="create()" [disabled]="saving()">
          {{ saving() ? 'Création…' : "Créer l'exercice" }}
        </button>
      </div>
    }

    <div class="card">
      @if (loading()) {
        <p class="empty-row">Chargement…</p>
      } @else if (exercices().length === 0) {
        <p class="empty-row">Aucun exercice. Créez le premier exercice comptable.</p>
      } @else {
        <table class="data-table">
          <thead>
          <tr>
            <th>Année</th>
            <th>Période</th>
            <th>Statut</th>
            <th>Résultat net</th>
            <th>Clôturé le</th>
            @if (canCloture()) { <th>Actions</th> }
          </tr>
          </thead>
          <tbody>
            @for (e of exercices(); track e.id) {
              <tr>
                <td class="annee">{{ e.annee }}</td>
                <td>{{ e.date_debut | date:'dd/MM/yyyy' }} → {{ e.date_fin | date:'dd/MM/yyyy' }}</td>
                <td>
                  <span class="badge" [ngClass]="statutBadge(e.statut)">{{ statutLabel(e.statut) }}</span>
                </td>
                <td [class.negatif]="(e.resultat_net ?? 0) < 0">
                  {{ e.resultat_net !== null ? (e.resultat_net | montant) : '—' }}
                </td>
                <td>{{ e.date_cloture ? (e.date_cloture | date:'dd/MM/yyyy HH:mm') : '—' }}</td>
                @if (canCloture()) {
                  <td class="actions">
                    @if (e.statut === 'OUVERT') {
                      <button class="btn btn-danger btn-sm" (click)="ouvrirWizard(e)">Clôturer</button>
                    } @else if (e.statut === 'EN_COURS_CLOTURE') {
                      <button class="btn btn-secondary btn-sm" (click)="annulerCloture(e)" [disabled]="saving()">
                        Annuler la clôture
                      </button>
                    }
                  </td>
                }
              </tr>
            }
          </tbody>
        </table>
      }
    </div>

    <!-- ── Wizard clôture ──────────────────────────────────────────────────── -->
    @if (wizardExercice(); as exo) {
      <div class="modal-backdrop" (click)="step() !== 3 ? fermerWizard() : null">
        <div class="modal" (click)="$event.stopPropagation()">
          <div class="wizard-steps">
            <span class="step" [class.step--active]="step() === 1" [class.step--done]="step() > 1">1. Vérification</span>
            <span class="step" [class.step--active]="step() === 2" [class.step--done]="step() > 2">2. Confirmation</span>
            <span class="step" [class.step--active]="step() === 3">3. Clôture</span>
          </div>

          @if (step() === 1) {
            <h2>Vérification préalable — Exercice {{ exo.annee }}</h2>
            @if (previewLoading()) {
              <p class="empty-row">Simulation de la clôture…</p>
            } @else if (preview(); as p) {
              <div class="preview-grid">
                <div class="kpi">
                  <span class="kpi-label">Résultat net simulé</span>
                  <span class="kpi-value" [class.negatif]="p.resultat_net < 0">{{ p.resultat_net | montant }}</span>
                </div>
                <div class="kpi">
                  <span class="kpi-label">Total charges</span>
                  <span class="kpi-value">{{ p.total_charges | montant }}</span>
                </div>
                <div class="kpi">
                  <span class="kpi-label">Total produits</span>
                  <span class="kpi-value">{{ p.total_produits | montant }}</span>
                </div>
                <div class="kpi">
                  <span class="kpi-label">Écritures (charges / produits)</span>
                  <span class="kpi-value">{{ p.nb_ecritures_charges }} / {{ p.nb_ecritures_produits }}</span>
                </div>
              </div>
              @for (w of p.warnings; track w) {
                <div class="alert-warning">⚠️ {{ w }}</div>
              }
              @if (wizardError()) {
                <div class="alert-error">{{ wizardError() }}</div>
              }
              <div class="modal-footer">
                <button class="btn btn-secondary" (click)="fermerWizard()">Annuler</button>
                <button class="btn btn-primary" (click)="step.set(2)">Continuer</button>
              </div>
            } @else if (wizardError()) {
              <div class="alert-error">{{ wizardError() }}</div>
              <div class="modal-footer">
                <button class="btn btn-secondary" (click)="fermerWizard()">Fermer</button>
              </div>
            }
          }

          @if (step() === 2) {
            <h2>Confirmation — Exercice {{ exo.annee }}</h2>
            <p>
              Résultat net qui sera comptabilisé :
              <strong [class.negatif]="(preview()?.resultat_net ?? 0) < 0">
                {{ preview()?.resultat_net | montant }}
              </strong>
            </p>
            <p class="irreversible">
              Cette action est irréversible. Les écritures générées seront verrouillées.
            </p>
            <div class="form-group">
              <label>Tapez <code>{{ confirmationAttendue() }}</code> pour confirmer :</label>
              <input class="form-control" [(ngModel)]="confirmationSaisie" autocomplete="off" />
            </div>
            <div class="modal-footer">
              <button class="btn btn-secondary" (click)="step.set(1)">Retour</button>
              <button class="btn btn-danger" [disabled]="confirmationSaisie !== confirmationAttendue()" (click)="lancerCloture()">
                Lancer la clôture
              </button>
            </div>
          }

          @if (step() === 3) {
            <h2>Clôture — Exercice {{ exo.annee }}</h2>
            @if (clotureEnCours()) {
              <div class="spinner-zone">
                <div class="spinner"></div>
                <p>Clôture en cours, ne fermez pas cette fenêtre…</p>
              </div>
            } @else if (clotureOk()) {
              <div class="result-zone">
                <div class="icon-ok">✓</div>
                <p><strong>Exercice {{ exo.annee }} clos avec succès.</strong></p>
                <p>Résultat net : <strong>{{ resultatFinal() | montant }}</strong></p>
              </div>
              <div class="modal-footer">
                <button class="btn btn-primary" (click)="fermerWizard(true)">Fermer</button>
              </div>
            } @else {
              <div class="alert-error">{{ wizardError() }}</div>
              <div class="modal-footer">
                <button class="btn btn-secondary" (click)="step.set(1)">Retour</button>
              </div>
            }
          }
        </div>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .card-title { margin: 0 0 1rem; font-size: 1rem; }
    .mb-4 { margin-bottom: 1rem; }
    .form-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.75rem; margin-bottom: 1rem; }
    .form-group label { display: block; margin-bottom: 0.35rem; font-size: 0.8rem; font-weight: 600; }
    .form-control { width: 100%; border: 1px solid var(--border-color); border-radius: 4px; padding: 0.5rem 0.65rem; box-sizing: border-box; }
    .annee { font-weight: 600; }
    .negatif { color: var(--danger); }
    .badge { padding: 0.2rem 0.55rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--ouvert { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--cloture-cours { background: var(--primary-bg); color: var(--primary-dark); animation: pulse 1.5s infinite; }
    .badge--clos { background: var(--neutral-bg); color: var(--text-secondary); }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.55; } }
    .actions { white-space: nowrap; }
    .btn { border: none; border-radius: 4px; padding: 0.5rem 1rem; cursor: pointer; font-weight: 500; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-danger { background: var(--danger); color: var(--on-primary); }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.75rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger); color: var(--danger); border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--success-bg); border-left: 4px solid var(--success); color: var(--success); border-radius: 4px; }
    .alert-warning { margin: 0.5rem 0; padding: 0.6rem 0.9rem; background: var(--primary-bg); border-left: 4px solid var(--primary); color: var(--primary-dark); border-radius: 4px; font-size: 0.85rem; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); display: flex; align-items: center; justify-content: center; z-index: 50; padding: 1rem; }
    .modal { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; width: 100%; max-width: 560px; max-height: 90vh; overflow-y: auto; }
    .modal h2 { margin: 0 0 1rem; font-size: 1.1rem; }
    .modal-footer { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 1.25rem; }
    .wizard-steps { display: flex; gap: 0.5rem; margin-bottom: 1.25rem; flex-wrap: wrap; }
    .step { font-size: 0.75rem; font-weight: 600; padding: 0.3rem 0.7rem; border-radius: 999px; background: var(--neutral-bg); color: var(--text-tertiary); }
    .step--active { background: var(--primary-bg); color: var(--primary-dark); }
    .step--done { background: var(--success-bg); color: var(--success); }
    .preview-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-bottom: 0.75rem; }
    .kpi { background: var(--bg-hover); border-radius: 4px; padding: 0.75rem; display: flex; flex-direction: column; gap: 0.25rem; }
    .kpi-label { font-size: 0.72rem; color: var(--text-secondary); }
    .kpi-value { font-size: 1.05rem; font-weight: 700; }
    .irreversible { color: var(--danger); font-weight: 600; }
    code { background: var(--neutral-bg); padding: 0.1rem 0.4rem; border-radius: 4px; }
    .spinner-zone { text-align: center; padding: 1.5rem 0; }
    .spinner { width: 42px; height: 42px; margin: 0 auto 1rem; border: 4px solid var(--border-light); border-top-color: var(--primary); border-radius: 50%; animation: spin 0.8s linear infinite; }
    @keyframes spin { to { transform: rotate(360deg); } }
    .result-zone { text-align: center; padding: 1rem 0; }
    .icon-ok { width: 52px; height: 52px; margin: 0 auto 0.75rem; border-radius: 50%; background: var(--success-bg); color: var(--success); font-size: 1.8rem; display: flex; align-items: center; justify-content: center; }
    @media (max-width: 900px) {
      .form-grid, .preview-grid { grid-template-columns: 1fr; }
      .page-header { flex-direction: column; }
      .card { overflow-x: auto; }
      .data-table { min-width: 720px; }
    }
  `],
})
export class ExercicesPage implements OnInit {
  private comptaApi  = inject(ComptaApiService);
  private auth       = inject(AuthService);
  private destroyRef = inject(DestroyRef);

  exercices = signal<ExerciceComptable[]>([]);
  loading = signal(false);
  saving = signal(false);
  error = signal('');
  success = signal('');
  showForm = signal(false);

  wizardExercice = signal<ExerciceComptable | null>(null);
  step = signal<WizardStep>(1);
  preview = signal<PreviewCloture | null>(null);
  previewLoading = signal(false);
  wizardError = signal('');
  clotureEnCours = signal(false);
  clotureOk = signal(false);
  resultatFinal = signal<number | null>(null);
  confirmationSaisie = '';

  canWrite = computed(() => this.auth.user()?.permissions?.includes('exercice.write') ?? false);
  canCloture = computed(() => this.auth.user()?.permissions?.includes('exercice.cloture') ?? false);
  confirmationAttendue = computed(() => `CLÔTURER ${this.wizardExercice()?.annee ?? ''}`);

  form = {
    annee: new Date().getFullYear(),
    date_debut: `${new Date().getFullYear()}-01-01`,
    date_fin: `${new Date().getFullYear()}-12-31`,
  };

  ngOnInit(): void {
    this.load();
  }

  onAnneeChange(annee: number): void {
    if (annee >= 2000 && annee <= 2100) {
      this.form.date_debut = `${annee}-01-01`;
      this.form.date_fin = `${annee}-12-31`;
    }
  }

  statutLabel(statut: string): string {
    switch (statut) {
      case 'OUVERT': return 'Ouvert';
      case 'EN_COURS_CLOTURE': return 'Clôture en cours';
      case 'CLOS': return 'Clos';
      default: return statut;
    }
  }

  statutBadge(statut: string): string {
    switch (statut) {
      case 'OUVERT': return 'badge--ouvert';
      case 'EN_COURS_CLOTURE': return 'badge--cloture-cours';
      default: return 'badge--clos';
    }
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');
    this.comptaApi.getExercices().pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (res: any) => {
        this.exercices.set([...res.data].sort((a, b) => b.annee - a.annee));
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les exercices.'));
        this.loading.set(false);
      },
    });
  }

  create(): void {
    this.saving.set(true);
    this.error.set('');
    this.comptaApi.createExercice({
      annee: Number(this.form.annee),
      date_debut: new Date(this.form.date_debut).toISOString(),
      date_fin: new Date(`${this.form.date_fin}T23:59:59`).toISOString(),
    }).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.saving.set(false);
        this.showForm.set(false);
        this.success.set(`Exercice ${this.form.annee} créé.`);
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Création impossible.'));
        this.saving.set(false);
      },
    });
  }

  ouvrirWizard(exercice: ExerciceComptable): void {
    this.wizardExercice.set(exercice);
    this.step.set(1);
    this.preview.set(null);
    this.wizardError.set('');
    this.clotureOk.set(false);
    this.clotureEnCours.set(false);
    this.confirmationSaisie = '';
    this.previewLoading.set(true);

    this.comptaApi.previewCloture(exercice.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (res: any) => {
        this.preview.set(res.data);
        this.previewLoading.set(false);
      },
      error: (err: any) => {
        this.wizardError.set(getApiErrorMessage(err, 'Simulation de clôture impossible.'));
        this.previewLoading.set(false);
      },
    });
  }

  lancerCloture(): void {
    const exercice = this.wizardExercice();
    if (!exercice || this.confirmationSaisie !== this.confirmationAttendue()) return;
    this.step.set(3);
    this.clotureEnCours.set(true);
    this.wizardError.set('');

    this.comptaApi.executerCloture(exercice.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (res: any) => {
        this.clotureEnCours.set(false);
        this.clotureOk.set(true);
        this.resultatFinal.set(res.data.resultat_net);
      },
      error: (err: any) => {
        this.clotureEnCours.set(false);
        this.clotureOk.set(false);
        this.wizardError.set(getApiErrorMessage(err, 'La clôture a échoué.'));
      },
    });
  }

  annulerCloture(exercice: ExerciceComptable): void {
    if (!confirm(`Annuler la clôture en cours de l'exercice ${exercice.annee} ?`)) return;
    this.saving.set(true);
    this.comptaApi.annulerCloture(exercice.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => {
        this.saving.set(false);
        this.success.set(`Clôture de l'exercice ${exercice.annee} annulée.`);
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Annulation impossible.'));
        this.saving.set(false);
      },
    });
  }

  fermerWizard(reload = false): void {
    if (this.clotureEnCours()) return;
    this.wizardExercice.set(null);
    if (reload || this.clotureOk()) this.load();
  }
}
