import { Component, OnInit, inject, signal } from '@angular/core';
import { DecimalPipe, NgClass } from '@angular/common';
import { ApiService } from '../../services/api.service';
import { Balance, Resultat } from '../../models';

@Component({
  selector: 'app-rapports',
  standalone: true,
  imports: [DecimalPipe, NgClass],
  template: `
    <div class="page-header">
      <h1>Rapports Comptables</h1>
    </div>

    <div class="controls">
      <div class="form-group">
        <label>Exercice</label>
        <input type="number" [value]="exercice()" (change)="onExercice($event)" class="form-control" min="2000" max="2099" />
      </div>
      <div class="form-group">
        <label>Rapport</label>
        <select class="form-control" (change)="onTab($event)">
          <option value="balance">Balance des comptes</option>
          <option value="resultat">Compte de résultat</option>
          <option value="fec">Export FEC</option>
        </select>
      </div>
      <button class="btn btn-primary" (click)="load()">Générer</button>
    </div>

    @if (loading()) { <div class="loading">Chargement…</div> }

    @if (tab() === 'balance' && balance()) {
      <div class="card">
        <div class="rapport-header">
          <h2>Balance des Comptes — {{ balance()!.exercice }}</h2>
          <span class="periode">{{ balance()!.date_debut }} → {{ balance()!.date_fin }}</span>
        </div>
        <table class="table">
          <thead>
            <tr>
              <th>Cl.</th><th>Numéro</th><th>Libellé</th>
              <th class="text-right">Débit</th><th class="text-right">Crédit</th>
              <th class="text-right">Solde D</th><th class="text-right">Solde C</th>
            </tr>
          </thead>
          <tbody>
            @for (l of balance()!.lignes; track l.compte_numero) {
              <tr [ngClass]="classeStyle(l.classe)">
                <td>{{ l.classe }}</td>
                <td class="mono">{{ l.compte_numero }}</td>
                <td>{{ l.compte_libelle }}</td>
                <td class="text-right">{{ l.debit_total | number:'1.2-2' }}</td>
                <td class="text-right">{{ l.credit_total | number:'1.2-2' }}</td>
                <td class="text-right debit">{{ l.solde_debiteur | number:'1.2-2' }}</td>
                <td class="text-right credit">{{ l.solde_crediteur | number:'1.2-2' }}</td>
              </tr>
            }
          </tbody>
          <tfoot>
            <tr class="total-row">
              <td colspan="3"><strong>TOTAUX</strong></td>
              <td class="text-right"><strong>{{ balance()!.total_debit | number:'1.2-2' }}</strong></td>
              <td class="text-right"><strong>{{ balance()!.total_credit | number:'1.2-2' }}</strong></td>
              <td colspan="2"></td>
            </tr>
          </tfoot>
        </table>
      </div>
    }

    @if (tab() === 'resultat' && resultat()) {
      <div class="resultat-grid">
        <div class="card">
          <h2 class="section-title section-title--charges">Charges</h2>
          <table class="table">
            <thead><tr><th>Compte</th><th>Libellé</th><th class="text-right">Montant</th></tr></thead>
            <tbody>
              @for (l of resultat()!.charges; track l.compte_numero) {
                <tr><td class="mono">{{ l.compte_numero }}</td><td>{{ l.compte_libelle }}</td><td class="text-right debit">{{ l.montant | number:'1.2-2' }}</td></tr>
              }
            </tbody>
            <tfoot>
              <tr class="total-row"><td colspan="2"><strong>Total Charges</strong></td><td class="text-right debit"><strong>{{ resultat()!.total_charges | number:'1.2-2' }}</strong></td></tr>
            </tfoot>
          </table>
        </div>
        <div class="card">
          <h2 class="section-title section-title--produits">Produits</h2>
          <table class="table">
            <thead><tr><th>Compte</th><th>Libellé</th><th class="text-right">Montant</th></tr></thead>
            <tbody>
              @for (l of resultat()!.produits; track l.compte_numero) {
                <tr><td class="mono">{{ l.compte_numero }}</td><td>{{ l.compte_libelle }}</td><td class="text-right credit">{{ l.montant | number:'1.2-2' }}</td></tr>
              }
            </tbody>
            <tfoot>
              <tr class="total-row"><td colspan="2"><strong>Total Produits</strong></td><td class="text-right credit"><strong>{{ resultat()!.total_produits | number:'1.2-2' }}</strong></td></tr>
            </tfoot>
          </table>
        </div>
      </div>
      <div class="resultat-net" [class.resultat-net--positif]="resultat()!.resultat_net >= 0" [class.resultat-net--negatif]="resultat()!.resultat_net < 0">
        Résultat net {{ resultat()!.exercice }} :
        <strong>{{ resultat()!.resultat_net | number:'1.2-2' }} €</strong>
        {{ resultat()!.resultat_net >= 0 ? '(Bénéfice)' : '(Perte)' }}
      </div>
    }

    @if (tab() === 'fec') {
      <div class="card fec-card">
        <h2>Export FEC — Fichier des Écritures Comptables</h2>
        <p>Télécharger le fichier FEC conforme à la norme DGFiP (article L47 A du LPF) pour l'exercice {{ exercice() }}.</p>
        <a [href]="fecUrl()" class="btn btn-primary" download>⬇ Télécharger FEC {{ exercice() }}.txt</a>
        <p class="fec-note">Format : texte délimité par |, encodage UTF-8, 18 colonnes obligatoires.</p>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .controls { display: flex; gap: 1rem; align-items: flex-end; margin-bottom: 1.5rem; background: white; padding: 1rem; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
    .form-group { display: flex; flex-direction: column; gap: 0.25rem; }
    .form-group label { font-size: 0.875rem; font-weight: 500; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid #d1d5db; border-radius: 6px; font-size: 0.875rem; }
    .card { background: white; border-radius: 8px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 1rem; }
    .rapport-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
    .rapport-header h2 { font-size: 1.1rem; font-weight: 700; margin: 0; }
    .periode { font-size: 0.875rem; color: #6b7280; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.5rem 0.75rem; text-align: left; border-bottom: 1px solid #f3f4f6; }
    .table th { font-weight: 600; color: #6b7280; font-size: 0.75rem; text-transform: uppercase; }
    .text-right { text-align: right; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .debit { color: #dc2626; }
    .credit { color: #16a34a; }
    .total-row { background: #f9fafb; font-weight: 600; }
    .classe-1, .classe-2, .classe-3, .classe-5 { background: #f0fdf4; }
    .classe-4 { background: #eff6ff; }
    .classe-6 { background: #fff7ed; }
    .classe-7 { background: #f0fdf4; }
    .resultat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1rem; }
    .section-title { font-size: 1rem; font-weight: 700; margin-bottom: 0.75rem; }
    .section-title--charges { color: #dc2626; }
    .section-title--produits { color: #16a34a; }
    .resultat-net { padding: 1.5rem; border-radius: 8px; text-align: center; font-size: 1.2rem; margin-top: 0.5rem; }
    .resultat-net--positif { background: #d1fae5; color: #065f46; }
    .resultat-net--negatif { background: #fee2e2; color: #991b1b; }
    .fec-card p { color: #6b7280; margin-bottom: 1rem; }
    .fec-note { font-size: 0.8rem; color: #9ca3af; margin-top: 0.75rem; }
    .loading { text-align: center; padding: 2rem; color: #6b7280; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; text-decoration: none; display: inline-block; }
    .btn-primary { background: #3b82f6; color: white; }
  `],
})
export class RapportsPage {
  private api = inject(ApiService);

  exercice = signal(new Date().getFullYear());
  tab = signal<'balance' | 'resultat' | 'fec'>('balance');
  balance = signal<Balance | null>(null);
  resultat = signal<Resultat | null>(null);
  loading = signal(false);

  fecUrl(): string { return this.api.getFecUrl(this.exercice()); }

  onExercice(e: Event): void {
    this.exercice.set(Number((e.target as HTMLInputElement).value));
  }

  onTab(e: Event): void {
    this.tab.set((e.target as HTMLSelectElement).value as any);
    this.balance.set(null); this.resultat.set(null);
  }

  load(): void {
    this.loading.set(true);
    if (this.tab() === 'balance') {
      this.api.getBalance(this.exercice()).subscribe(b => { this.balance.set(b); this.loading.set(false); });
    } else if (this.tab() === 'resultat') {
      this.api.getResultat(this.exercice()).subscribe(r => { this.resultat.set(r); this.loading.set(false); });
    } else {
      this.loading.set(false);
    }
  }

  classeStyle(classe: number): string { return `classe-${classe}`; }
}
