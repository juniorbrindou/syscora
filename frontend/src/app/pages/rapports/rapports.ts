import { Component, inject, signal, computed } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { ApiService } from '../../services/api.service';
import { Balance, Resultat } from '../../models';

@Component({
  selector: 'app-rapports',
  standalone: true,
  imports: [DecimalPipe],
  templateUrl: './rapports.html',
  styleUrl: './rapports.css',
})
export class RapportsPage {
  private api = inject(ApiService);

  exercice   = signal(new Date().getFullYear());
  tab        = signal<'balance' | 'resultat' | 'fec'>('balance');
  balance    = signal<Balance | null>(null);
  resultat   = signal<Resultat | null>(null);
  loading    = signal(false);
  generated  = signal(false);

  fecUrl = computed(() => this.api.getFecUrl(this.exercice()));

  setTab(t: 'balance' | 'resultat' | 'fec'): void {
    this.tab.set(t);
    this.balance.set(null);
    this.resultat.set(null);
    this.generated.set(false);
  }

  onExercice(e: Event): void {
    this.exercice.set(Number((e.target as HTMLInputElement).value));
    this.balance.set(null);
    this.resultat.set(null);
    this.generated.set(false);
  }

  load(): void {
    this.loading.set(true);
    this.generated.set(false);
    if (this.tab() === 'balance') {
      this.api.getBalance(this.exercice()).subscribe({
        next: b => { this.balance.set(b); this.loading.set(false); this.generated.set(true); },
        error: () => this.loading.set(false),
      });
    } else if (this.tab() === 'resultat') {
      this.api.getResultat(this.exercice()).subscribe({
        next: r => { this.resultat.set(r); this.loading.set(false); this.generated.set(true); },
        error: () => this.loading.set(false),
      });
    } else {
      this.loading.set(false);
      this.generated.set(true);
    }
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
      .filter(c => { if (seen.has(c)) return false; seen.add(c); return true; });
  }

  lignesByClasse(classe: number) {
    return (this.balance()?.lignes ?? []).filter(l => l.classe === classe);
  }

  get resultatNet(): number { return this.resultat()?.resultat_net ?? 0; }
  get isPositif(): boolean { return this.resultatNet >= 0; }
}
