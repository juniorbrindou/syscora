import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { DeviseService } from '../../shared/devise/devise.service';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { forkJoin } from 'rxjs';
import { DatePipe, DecimalPipe, NgClass } from '@angular/common';
import { RouterLink } from '@angular/router';
import { FormBuilder, ReactiveFormsModule, Validators, FormsModule } from '@angular/forms';
import { RapportsApiService } from '../../services/api/rapports-api.service';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { ExportButtonComponent } from '../../shared/export-button/export-button';
import { AxeAnalytique, CompteAnalytique, EcritureAnalytique, ExportFormat, SectionAnalytique } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';
import { axeTypeBadgeClass } from '../../utils/axe-badge';

@Component({
  selector: 'app-ecritures',
  standalone: true,
  imports: [ReactiveFormsModule, FormsModule, DatePipe, DecimalPipe, NgClass, RouterLink, ExportButtonComponent],
  templateUrl: './ecritures.html',
  styleUrl: './ecritures.css',
})
export class EcrituresPage implements OnInit {
  devise = inject(DeviseService);
  private rapportsApi = inject(RapportsApiService);
  private comptaApi   = inject(ComptaApiService);
  private fb          = inject(FormBuilder);
  private destroyRef  = inject(DestroyRef);

  ecritures = signal<EcritureAnalytique[]>([]);
  comptes = signal<CompteAnalytique[]>([]);
  axes = signal<AxeAnalytique[]>([]);
  sections = signal<SectionAnalytique[]>([]);
  showForm = signal(false);
  showRepartition = signal(false);
  repartitionEcritureId = signal<number | null>(null);
  repartitionLignes = signal<{ axe_id: number; section_id: number | null; pourcentage: number }[]>([
    { axe_id: 0, section_id: null, pourcentage: 100 },
  ]);
  submitting = signal(false);
  repartitionSaving = signal(false);
  error = signal('');
  success = signal('');

  readonly exportFormats: ExportFormat[] = ['xlsx', 'csv'];
  exportEcrituresFn = (format: ExportFormat) => this.rapportsApi.exportEcritures({ format });

  form = this.fb.group({
    date_ecriture: ['', Validators.required],
    libelle: ['', [Validators.required, Validators.maxLength(500)]],
    montant: [null as number | null, [Validators.required, Validators.min(0.01)]],
    sens: ['DEBIT', Validators.required],
    devise: [this.devise.devise(), [Validators.required, Validators.minLength(3), Validators.maxLength(3)]],
    compte_id: [null as number | null, Validators.required],
    axe_id: [null as number | null, Validators.required],
  });

  ngOnInit(): void {
    this.loadAll();
  }

  loadAll(): void {
    forkJoin({
      ecritures: this.comptaApi.getEcritures(),
      comptes: this.comptaApi.getComptes(),
      axes: this.comptaApi.getAxes(),
      sections: this.comptaApi.getSections(0, 200),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(({ ecritures, comptes, axes, sections }) => {
        this.ecritures.set(ecritures);
        this.comptes.set(comptes.filter((x) => x.is_active));
        this.axes.set(axes.filter((x) => x.is_active));
        this.sections.set(sections.data);
      });
  }

  toggleForm(): void {
    this.showForm.update((v) => !v);
    if (!this.showForm()) {
      this.form.reset({ sens: 'DEBIT', devise: this.devise.devise() });
      this.error.set('');
      this.success.set('');
    }
  }

  submit(): void {
    if (this.form.invalid) return;
    this.submitting.set(true);
    this.error.set('');
    this.success.set('');

    const v = this.form.value;
    // Ensure ISO date format
    const dateStr = v.date_ecriture
      ? new Date(v.date_ecriture).toISOString()
      : '';

    const compteId = Number(v.compte_id);
    const axeId = Number(v.axe_id);
    if (!compteId || !axeId || isNaN(compteId) || isNaN(axeId)) {
      this.error.set('Compte et axe analytique sont requis.');
      this.submitting.set(false);
      return;
    }

    const payload = {
      date_ecriture: dateStr,
      libelle: v.libelle!,
      montant: Number(v.montant),
      sens: v.sens as 'DEBIT' | 'CREDIT',
      devise: (v.devise || this.devise.devise()).toUpperCase(),
      compte_id: compteId,
      axe_id: axeId,
    };

    this.comptaApi.createEcriture(payload).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (e) => {
        this.success.set(`Écriture ${e.reference} enregistrée avec succès.`);
        this.form.reset({ sens: 'DEBIT', devise: this.devise.devise() });
        this.submitting.set(false);
        this.comptaApi.getEcritures().pipe(takeUntilDestroyed(this.destroyRef)).subscribe((list) => this.ecritures.set(list));
      },
      error: (err: any) => {
        this.error.set(err.error?.detail ?? 'Erreur lors de l\'enregistrement');
        this.submitting.set(false);
      },
    });
  }

  formatMontant(value: number, sens: string): string {
    const formatted = this.devise.nombre(value);
    return sens === 'DEBIT' ? `- ${formatted}` : `+ ${formatted}`;
  }

  sensBadge(sens: string): string {
    return sens === 'DEBIT' ? 'badge--danger' : 'badge--success';
  }

  openRepartition(e: EcritureAnalytique): void {
    this.repartitionEcritureId.set(e.id);
    this.repartitionLignes.set([{ axe_id: e.axe_id, section_id: null, pourcentage: 100 }]);
    this.showRepartition.set(true);
    this.error.set('');
  }

  closeRepartition(): void { this.showRepartition.set(false); }

  addRepartitionLigne(): void {
    const axes = this.axes();
    this.repartitionLignes.update(lines => [...lines, { axe_id: axes[0]?.id ?? 0, section_id: null, pourcentage: 0 }]);
  }

  repartitionTotal(): number {
    return this.repartitionLignes().reduce((s, l) => s + Number(l.pourcentage || 0), 0);
  }

  saveRepartition(): void {
    const ecritureId = this.repartitionEcritureId();
    if (!ecritureId || Math.abs(this.repartitionTotal() - 100) > 0.01) {
      this.error.set('La somme des pourcentages doit être 100 %.');
      return;
    }
    this.repartitionSaving.set(true);
    this.comptaApi.createRepartition({ ecriture_id: ecritureId, lignes: this.repartitionLignes() }).subscribe({
      next: () => { this.closeRepartition(); this.repartitionSaving.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err, 'Répartition impossible.')); this.repartitionSaving.set(false); },
    });
  }

  sectionsForAxe(axeId: number): SectionAnalytique[] {
    return this.sections().filter(s => s.axe_id === axeId && s.is_active);
  }

  axeBadgeClass(type: string | undefined): string {
    return axeTypeBadgeClass(type);
  }
}
