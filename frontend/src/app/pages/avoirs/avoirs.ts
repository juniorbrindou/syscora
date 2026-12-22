import { Component, OnInit, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { DatePipe, DecimalPipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { Avoir, AvoirStatut, Tiers } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';
import { PiecesJointesModalComponent } from '../../shared/pieces-jointes/pieces-jointes-modal';

@Component({
  selector: 'app-avoirs',
  standalone: true,
  imports: [MontantPipe, DatePipe, DecimalPipe, NgClass, FormsModule, PiecesJointesModalComponent],
  template: `
    <div class="page-header">
      <div>
        <h1>Avoirs</h1>
        <p class="subtitle">Crédit notes liés aux factures émises</p>
      </div>
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }
    @if (success()) {
      <div class="alert-success">{{ success() }}</div>
    }

    <div class="card mb-4">
      <div class="filters">
        <div class="form-group">
          <label>Tiers</label>
          <select class="form-control" [(ngModel)]="filtres.tiers_id" (ngModelChange)="load()">
            <option [ngValue]="undefined">Tous</option>
            @for (t of tiers(); track t.id) {
              <option [ngValue]="t.id">{{ t.raison_sociale }}</option>
            }
          </select>
        </div>
        <div class="form-group">
          <label>Statut</label>
          <select class="form-control" [(ngModel)]="filtres.statut" (ngModelChange)="load()">
            <option [ngValue]="undefined">Tous</option>
            <option value="BROUILLON">Brouillon</option>
            <option value="EMIS">Émis</option>
            <option value="ANNULE">Annulé</option>
          </select>
        </div>
        <div class="form-group">
          <label>Du</label>
          <input class="form-control" type="date" [(ngModel)]="filtres.date_debut" (ngModelChange)="load()" />
        </div>
        <div class="form-group">
          <label>Au</label>
          <input class="form-control" type="date" [(ngModel)]="filtres.date_fin" (ngModelChange)="load()" />
        </div>
      </div>
    </div>

    <div class="card">
      @if (loading()) {
        <p class="empty-row">Chargement…</p>
      } @else if (avoirs().length === 0) {
        <p class="empty-row">Aucun avoir. Créez un avoir depuis une facture émise (page Factures).</p>
      } @else {
        <table class="data-table">
          <thead>
          <tr>
            <th>Numéro</th>
            <th>Date</th>
            <th>Facture d'origine</th>
            <th>Tiers</th>
            <th class="num">Montant TTC</th>
            <th>Statut</th>
            <th>Actions</th>
          </tr>
          </thead>
          <tbody>
            @for (a of avoirs(); track a.id) {
              <tr>
                <td class="mono">{{ a.numero_avoir }}</td>
                <td>{{ a.date_avoir | date:'dd/MM/yyyy' }}</td>
                <td>#{{ a.facture_origine_id }}</td>
                <td>{{ tiersNom(a.tiers_id) }}</td>
                <td class="num">{{ a.montant_ttc | montant }}</td>
                <td><span class="badge" [ngClass]="statutBadge(a.statut)">{{ a.statut }}</span></td>
                <td class="actions">
                  <button class="btn btn-secondary btn-sm" (click)="voir(a)">Voir</button>
                  @if (a.statut === 'BROUILLON') {
                    <button class="btn btn-primary btn-sm" (click)="emettre(a)" [disabled]="saving()">Émettre</button>
                    <button class="btn btn-danger btn-sm" (click)="supprimer(a)" [disabled]="saving()">Supprimer</button>
                  }
                  @if (a.statut === 'EMIS') {
                    <button class="btn btn-secondary btn-sm" (click)="pdf(a)" [disabled]="saving()">PDF</button>
                    <button class="btn btn-danger btn-sm" (click)="annuler(a)" [disabled]="saving()">Annuler</button>
                  }
                  <button class="btn btn-secondary btn-sm" (click)="pjAvoir.set(a)" title="Pièces jointes">Pièces</button>
                </td>
              </tr>
            }
          </tbody>
        </table>
      }
    </div>

    <!-- ── Détail avoir ─────────────────────────────────────────────────── -->
    @if (detail(); as a) {
      <div class="modal-backdrop" (click)="detail.set(null)">
        <div class="modal" (click)="$event.stopPropagation()">
          <h2>Avoir {{ a.numero_avoir }}</h2>
          <p>
            <span class="badge" [ngClass]="statutBadge(a.statut)">{{ a.statut }}</span>
            · Facture d'origine #{{ a.facture_origine_id }}
            · {{ a.date_avoir | date:'dd/MM/yyyy' }}
          </p>
          <p><strong>Motif :</strong> {{ a.motif }}</p>

          <table class="data-table">
            <thead>
            <tr>
              <th>Désignation</th>
              <th class="num">Qté</th>
              <th class="num">PU HT</th>
              <th class="num">HT</th>
              <th class="num">TVA</th>
              <th class="num">TTC</th>
            </tr>
            </thead>
            <tbody>
              @for (l of a.lignes; track l.id) {
                <tr>
                  <td>{{ l.designation }}</td>
                  <td class="num">{{ l.quantite | number:'1.0-4' }}</td>
                  <td class="num">{{ l.prix_unitaire_ht | montant }}</td>
                  <td class="num">{{ l.montant_ht | montant }}</td>
                  <td class="num">{{ l.montant_tva | montant }}</td>
                  <td class="num">{{ l.montant_ttc | montant }}</td>
                </tr>
              }
            </tbody>
            <tfoot>
            <tr class="total">
              <td colspan="3">Totaux</td>
              <td class="num">{{ a.montant_ht | montant }}</td>
              <td class="num">{{ a.montant_tva | montant }}</td>
              <td class="num">{{ a.montant_ttc | montant }}</td>
            </tr>
            </tfoot>
          </table>

          <div class="modal-footer">
            @if (a.statut === 'BROUILLON') {
              <button class="btn btn-primary" (click)="emettre(a)" [disabled]="saving()">Émettre</button>
            }
            @if (a.statut === 'EMIS') {
              <button class="btn btn-secondary" (click)="pdf(a)">Télécharger le PDF</button>
              <button class="btn btn-danger" (click)="annuler(a)" [disabled]="saving()">Annuler l'avoir</button>
            }
            <button class="btn btn-secondary" (click)="detail.set(null)">Fermer</button>
          </div>
        </div>
      </div>
    }

    @if (pjAvoir(); as a) {
      <app-pieces-jointes-modal entiteType="AVOIR" [entiteId]="a.id"
                                [titre]="a.numero_avoir"
                                (close)="pjAvoir.set(null)" />
    }
  `,
  styles: [`
    .page-header { margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .mb-4 { margin-bottom: 1rem; }
    .filters { display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: flex-end; }
    .form-group label { display: block; margin-bottom: 0.35rem; font-size: 0.8rem; font-weight: 600; }
    .form-control { border: 1px solid var(--border-color); border-radius: 4px; padding: 0.5rem 0.65rem; box-sizing: border-box; min-width: 150px; }
    .num { text-align: right !important; white-space: nowrap; }
    .mono { font-family: ui-monospace, monospace; font-size: 0.82rem; }
    .badge { padding: 0.2rem 0.55rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--brouillon { background: var(--neutral-bg); color: var(--text-secondary); }
    .badge--emis { background: var(--success-bg); color: var(--success); }
    .badge--annule { background: var(--danger-bg); color: var(--danger); text-decoration: line-through; }
    .total td { font-weight: 700; background: var(--primary-bg); }
    .actions { white-space: nowrap; display: flex; gap: 0.3rem; }
    .btn { border: none; border-radius: 4px; padding: 0.5rem 1rem; cursor: pointer; font-weight: 500; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-danger { background: var(--danger); color: var(--on-primary); }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.75rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger); color: var(--danger); border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--success-bg); border-left: 4px solid var(--success); color: var(--success); border-radius: 4px; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); display: flex; align-items: center; justify-content: center; z-index: 50; padding: 1rem; }
    .modal { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; width: 100%; max-width: 680px; max-height: 90vh; overflow-y: auto; }
    .modal h2 { margin: 0 0 0.75rem; font-size: 1.1rem; }
    .modal-footer { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 1.25rem; flex-wrap: wrap; }
    @media (max-width: 900px) {
      .card { overflow-x: auto; }
      .data-table { min-width: 760px; }
    }
  `],
})
export class AvoirsPage implements OnInit {
  private facturationApi = inject(FacturationApiService);
  private route = inject(ActivatedRoute);

  avoirs = signal<Avoir[]>([]);
  tiers = signal<Tiers[]>([]);
  detail = signal<Avoir | null>(null);
  pjAvoir = signal<Avoir | null>(null);
  loading = signal(false);
  saving = signal(false);
  error = signal('');
  success = signal('');

  filtres: {
    tiers_id?: number;
    statut?: AvoirStatut;
    date_debut?: string;
    date_fin?: string;
    facture_id?: number;
  } = {};

  ngOnInit(): void {
    const factureId = this.route.snapshot.queryParamMap.get('facture_id');
    if (factureId) this.filtres.facture_id = Number(factureId);
    this.facturationApi.getTiers(0, 200).subscribe({ next: (t) => this.tiers.set(t.data), error: () => {} });
    this.load();
  }

  tiersNom(tiersId: number): string {
    return this.tiers().find(t => t.id === tiersId)?.raison_sociale ?? `#${tiersId}`;
  }

  statutBadge(statut: AvoirStatut): string {
    switch (statut) {
      case 'EMIS': return 'badge--emis';
      case 'ANNULE': return 'badge--annule';
      default: return 'badge--brouillon';
    }
  }

  load(): void {
    this.loading.set(true);
    this.error.set('');

    if (this.filtres.facture_id) {
      this.facturationApi.getAvoirsParFacture(this.filtres.facture_id).subscribe({
        next: (avoirs) => {
          this.avoirs.set(avoirs);
          this.loading.set(false);
        },
        error: (err: any) => {
          this.error.set(getApiErrorMessage(err, 'Impossible de charger les avoirs.'));
          this.loading.set(false);
        },
      });
      return;
    }

    this.facturationApi.getAvoirs({
      limit: 100,
      tiers_id: this.filtres.tiers_id,
      statut: this.filtres.statut,
      date_debut: this.filtres.date_debut ? new Date(this.filtres.date_debut).toISOString() : undefined,
      date_fin: this.filtres.date_fin ? new Date(`${this.filtres.date_fin}T23:59:59`).toISOString() : undefined,
    }).subscribe({
      next: (res: any) => {
        this.avoirs.set(res.data);
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les avoirs.'));
        this.loading.set(false);
      },
    });
  }

  voir(avoir: Avoir): void {
    this.detail.set(avoir);
  }

  emettre(avoir: Avoir): void {
    if (!confirm(`Émettre l'avoir ${avoir.numero_avoir} ? Une écriture comptable inverse sera générée.`)) return;
    this.saving.set(true);
    this.facturationApi.emettreAvoir(avoir.id).subscribe({
      next: (maj) => {
        this.saving.set(false);
        this.success.set(`Avoir ${maj.numero_avoir} émis.`);
        this.detail.set(null);
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Émission impossible.'));
        this.saving.set(false);
      },
    });
  }

  annuler(avoir: Avoir): void {
    if (!confirm(`Annuler l'avoir ${avoir.numero_avoir} ? L'écriture comptable liée sera supprimée.`)) return;
    this.saving.set(true);
    this.facturationApi.annulerAvoir(avoir.id).subscribe({
      next: () => {
        this.saving.set(false);
        this.success.set(`Avoir ${avoir.numero_avoir} annulé.`);
        this.detail.set(null);
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Annulation impossible.'));
        this.saving.set(false);
      },
    });
  }

  supprimer(avoir: Avoir): void {
    if (!confirm(`Supprimer définitivement le brouillon ${avoir.numero_avoir} ?`)) return;
    this.saving.set(true);
    this.facturationApi.deleteAvoir(avoir.id).subscribe({
      next: () => {
        this.saving.set(false);
        this.success.set('Avoir supprimé.');
        this.load();
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Suppression impossible.'));
        this.saving.set(false);
      },
    });
  }

  pdf(avoir: Avoir): void {
    this.facturationApi.getPdfAvoir(avoir.id).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${avoir.numero_avoir}.pdf`;
        a.click();
        URL.revokeObjectURL(url);
      },
      error: (err: any) => this.error.set(getApiErrorMessage(err, 'Téléchargement du PDF impossible.')),
    });
  }
}
