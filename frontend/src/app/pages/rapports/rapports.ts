import { Component, inject, signal, computed } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { DecimalPipe } from '@angular/common';
import { RapportsApiService } from '../../services/api/rapports-api.service';
import { Balance, Resultat, Bilan } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-rapports',
  standalone: true,
  imports: [MontantPipe],
  templateUrl: './rapports.html',
  styleUrl: './rapports.css',
})
export class RapportsPage {
  private rapportsApi = inject(RapportsApiService);

  exercice   = signal(new Date().getFullYear());
  tab        = signal<'balance' | 'resultat' | 'bilan' | 'fec'>('balance');
  moisDebut  = signal(1);
  moisFin    = signal(12);
  balance    = signal<Balance | null>(null);
  resultat   = signal<Resultat | null>(null);
  bilan      = signal<Bilan | null>(null);
  loading    = signal(false);
  generated  = signal(false);
  error      = signal('');
  fecDownloading = signal(false);

  fecUrl = computed(() => this.rapportsApi.getFecUrl(this.exercice()));

  setTab(t: 'balance' | 'resultat' | 'bilan' | 'fec'): void {
    this.tab.set(t);
    this.balance.set(null);
    this.resultat.set(null);
    this.bilan.set(null);
    this.generated.set(false);
    this.error.set('');
  }

  onExercice(e: Event): void {
    this.exercice.set(Number((e.target as HTMLInputElement).value));
    this.balance.set(null);
    this.resultat.set(null);
    this.bilan.set(null);
    this.generated.set(false);
  }

  onMoisDebut(e: Event): void {
    this.moisDebut.set(Number((e.target as HTMLInputElement).value) || 1);
  }

  onMoisFin(e: Event): void {
    this.moisFin.set(Number((e.target as HTMLInputElement).value) || 12);
  }

  load(): void {
    this.loading.set(true);
    this.generated.set(false);
    this.error.set('');
    if (this.tab() === 'balance') {
      this.rapportsApi.getBalance(this.exercice(), this.moisDebut(), this.moisFin()).subscribe({
        next: b => { this.balance.set(b); this.loading.set(false); this.generated.set(true); },
        error: (err: any) => { this.error.set(getApiErrorMessage(err, 'Erreur de génération de balance.')); this.loading.set(false); },
      });
    } else if (this.tab() === 'resultat') {
      this.rapportsApi.getResultat(this.exercice()).subscribe({
        next: r => { this.resultat.set(r); this.loading.set(false); this.generated.set(true); },
        error: (err: any) => { this.error.set(getApiErrorMessage(err, 'Erreur de génération du résultat.')); this.loading.set(false); },
      });
    } else if (this.tab() === 'bilan') {
      this.rapportsApi.getBilan(this.exercice()).subscribe({
        next: b => { this.bilan.set(b); this.loading.set(false); this.generated.set(true); },
        error: (err: any) => { this.error.set(getApiErrorMessage(err, 'Erreur de génération du bilan.')); this.loading.set(false); },
      });
    } else {
      this.loading.set(false);
      this.generated.set(true);
    }
  }

  downloadFec(): void {
    this.error.set('');
    this.fecDownloading.set(true);
    this.rapportsApi.downloadFec(this.exercice()).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `FEC_${this.exercice()}.txt`;
        a.click();
        URL.revokeObjectURL(url);
        this.fecDownloading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Téléchargement FEC impossible.'));
        this.fecDownloading.set(false);
      },
    });
  }

  classeLabel(classe: number): string {
    const map: Record<number, string> = {
      1: 'Comptes de capitaux',
      2: 'Comptes d\'immobilisations',
      3: 'Comptes de stocks',
      4: 'Comptes de tiers',
      5: 'Comptes financiers',
      6: 'Comptes de charges',
      7: 'Comptes de produits',
    };
    return map[classe] ?? `Classe ${classe}`;
  }

  classesByBalance(): number[] {
    const seen = new Set<number>();
    return (this.balance()?.lignes ?? [])
      .map(l => l.classe)
      .filter((c: any) => { if (seen.has(c)) return false; seen.add(c); return true; });
  }

  lignesByClasse(classe: number) {
    return (this.balance()?.lignes ?? []).filter(l => l.classe === classe);
  }

  get resultatNet(): number { return this.resultat()?.resultat_net ?? 0; }
  get isPositif(): boolean { return this.resultatNet >= 0; }
}
