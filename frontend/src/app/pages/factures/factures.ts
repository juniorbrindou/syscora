import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { forkJoin } from 'rxjs';
import { DatePipe, NgClass } from '@angular/common';
import { RouterLink } from '@angular/router';
import { RapportsApiService } from '../../services/api/rapports-api.service';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { TresorerieApiService } from '../../services/api/tresorerie-api.service';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { Article, ExportFormat, Facture, Tiers, TauxTVA, CompteBancaire } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';
import { PiecesJointesModalComponent } from '../../shared/pieces-jointes/pieces-jointes-modal';
import { ExportButtonComponent } from '../../shared/export-button/export-button';
import { AvoirModalComponent } from './components/avoir-modal/avoir-modal';
import { PaiementModalComponent } from './components/paiement-modal/paiement-modal';
import { FactureFormComponent } from './components/facture-form/facture-form';

@Component({
  selector: 'app-factures',
  standalone: true,
  imports: [MontantPipe, DatePipe, NgClass, RouterLink, ExportButtonComponent,
            AvoirModalComponent, PaiementModalComponent, FactureFormComponent,
            PiecesJointesModalComponent],
  template: `
    <div class="page-header">
      <div>
        <h1>Facturation</h1>
        <p class="subtitle">{{ total() }} facture(s) au total</p>
      </div>
      <div class="header-actions">
        <app-export-button [formats]="exportFormats" filename="factures" [exportFn]="exportFacturesFn" />
        <button class="btn btn-primary" (click)="nouvelle()">
          <span class="btn-icon">+</span> Nouvelle facture
        </button>
      </div>
    </div>

    <div class="filters-bar">
      <div class="filter-badges" role="group">
        <button type="button" class="badge badge--filter" [class.badge--filter-active]="typeFilter() === ''" (click)="setTypeFilter('')">Toutes</button>
        <button type="button" class="badge badge--vente badge--filter" [class.badge--filter-active]="typeFilter() === 'VENTE'" (click)="setTypeFilter('VENTE')">Ventes</button>
        <button type="button" class="badge badge--achat badge--filter" [class.badge--filter-active]="typeFilter() === 'ACHAT'" (click)="setTypeFilter('ACHAT')">Achats</button>
      </div>
      <div class="filter-badges" role="group">
        <button type="button" class="badge badge--filter" [class.badge--filter-active]="statutFilter() === ''" (click)="setStatutFilter('')">Tous statuts</button>
        <button type="button" class="badge badge--brouillon badge--filter" [class.badge--filter-active]="statutFilter() === 'BROUILLON'" (click)="setStatutFilter('BROUILLON')">Brouillon</button>
        <button type="button" class="badge badge--emise badge--filter" [class.badge--filter-active]="statutFilter() === 'EMISE'" (click)="setStatutFilter('EMISE')">Émises</button>
        <button type="button" class="badge badge--payee badge--filter" [class.badge--filter-active]="statutFilter() === 'PAYEE'" (click)="setStatutFilter('PAYEE')">Payées</button>
        <button type="button" class="badge badge--annulee badge--filter" [class.badge--filter-active]="statutFilter() === 'ANNULEE'" (click)="setStatutFilter('ANNULEE')">Annulées</button>
      </div>
    </div>

    @if (pageMessage()) {
      <div class="alert-error page-alert" role="alert">{{ pageMessage() }}</div>
    }

    <div class="card">
      @if (factures().length === 0) {
        <div class="empty-state">
          <div class="empty-icon">🧾</div>
          <p>Aucune facture trouvée.</p>
          <button class="btn btn-primary" (click)="nouvelle()">Créer la première facture</button>
        </div>
      } @else {
        <table class="data-table">
          <thead>
            <tr>
              <th>Numéro</th><th>Type</th><th>Tiers</th><th>Date</th>
              <th class="text-right">HT</th><th class="text-right">TVA</th><th class="text-right">TTC</th>
              <th>Statut</th><th>Actions</th>
            </tr>
          </thead>
          <tbody>
            @for (f of factures(); track f.id) {
              <tr>
                <td class="mono">{{ f.numero }}</td>
                <td><span class="badge" [class.badge--vente]="f.type==='VENTE'" [class.badge--achat]="f.type==='ACHAT'">{{ f.type }}</span></td>
                <td>{{ f.tiers?.raison_sociale || '—' }}</td>
                <td>{{ f.date_facture | date:'dd/MM/yyyy' }}</td>
                <td class="text-right">{{ f.total_ht | montant }}</td>
                <td class="text-right">{{ f.total_tva | montant }}</td>
                <td class="text-right"><strong>{{ f.total_ttc | montant }}</strong></td>
                <td>
                  <span class="badge" [ngClass]="statutBadge(f.statut)">{{ f.statut }}</span>
                  @if (enRetard(f)) { <span class="badge badge--retard">En retard</span> }
                </td>
                <td class="actions">
                  @if (f.statut === 'BROUILLON') {
                    <button class="btn btn-success btn-sm" (click)="emettre(f)">Émettre</button>
                    <button class="btn btn-secondary btn-sm" (click)="modifier(f)">Modifier</button>
                    <button class="btn btn-danger btn-sm" (click)="supprimer(f)">Supprimer</button>
                  }
                  @if (f.statut === 'EMISE' || f.statut === 'PAYEE') {
                    <button class="btn btn-secondary btn-sm" (click)="openPaiementModal(f)">Paiements</button>
                    <button class="btn btn-secondary btn-sm" (click)="avoirFacture.set(f)">Créer un avoir</button>
                    <a class="btn btn-secondary btn-sm" [routerLink]="['/avoirs']" [queryParams]="{ facture_id: f.id }">Avoirs</a>
                    @if (enRetard(f)) { <a class="btn btn-danger btn-sm" [routerLink]="['/relances']">Relancer</a> }
                  }
                  @if (canDownloadPdf(f)) {
                    <button class="btn btn-secondary btn-sm" (click)="downloadPdf(f)" [disabled]="pdfLoadingId() === f.id">
                      @if (pdfLoadingId() === f.id) { … } @else { PDF }
                    </button>
                  }
                  @if (f.type === 'VENTE' && (f.statut === 'EMISE' || f.statut === 'PAYEE')) {
                    <button class="btn btn-secondary btn-sm" (click)="exportFacturX(f)" [disabled]="facturxLoadingId() === f.id" title="Facture électronique Factur-X">
                      {{ facturxLoadingId() === f.id ? '…' : 'Factur-X' }}
                    </button>
                  }
                  <button class="btn btn-secondary btn-sm" (click)="pjFacture.set(f)" title="Pièces jointes">Pièces</button>
                </td>
              </tr>
            }
          </tbody>
        </table>
        <div class="pagination">
          <button class="btn btn-secondary" [disabled]="skip() === 0" (click)="prevPage()">← Précédent</button>
          <span>{{ total() }} factures</span>
          <button class="btn btn-secondary" [disabled]="factures().length < limit" (click)="nextPage()">Suivant →</button>
        </div>
      }
    </div>

    @if (avoirFacture(); as fa) {
      <app-avoir-modal [facture]="fa"
                       (close)="avoirFacture.set(null)"
                       (avoirSaved)="onAvoirSaved($event)" />
    }

    @if (selectedFactureForPaiement(); as f) {
      <app-paiement-modal [facture]="f" [comptesBancaires]="comptesBancaires()"
                          (close)="selectedFactureForPaiement.set(null)"
                          (factureUpdated)="load()" />
    }

    @if (showForm()) {
      <app-facture-form [tauxTVA]="tauxTVA()" [tiers]="tiers()" [articles]="articles()" [facture]="factureEnEdition()"
                        (close)="fermerForm()"
                        (saved)="load()"
                        (tiersAdded)="tiers.update(list => [...list, $event])" />
    }

    @if (pjFacture(); as f) {
      <app-pieces-jointes-modal entiteType="FACTURE" [entiteId]="f.id"
                                [titre]="f.numero"
                                (close)="pjFacture.set(null)" />
    }

    @if (facturxManquants(); as champs) {
      <div class="modal-backdrop" (click)="facturxManquants.set(null)"></div>
      <div class="modal modal--facturx">
        <div class="modal-header">
          <h2>Factur-X — informations manquantes</h2>
          <button class="modal-close" (click)="facturxManquants.set(null)">✕</button>
        </div>
        <div class="modal-body">
          <p>Les informations légales suivantes sont requises pour générer une facture électronique conforme EN 16931 :</p>
          <ul class="facturx-list">
            @for (champ of champs; track champ) {
              <li>{{ champ }}</li>
            }
          </ul>
          <p class="facturx-hint">Complétez la <a routerLink="/tiers">fiche tiers</a> ou les <a routerLink="/parametres-societe">paramètres société</a>, puis réessayez.</p>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" (click)="facturxManquants.set(null)">Fermer</button>
        </div>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1.5rem; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .subtitle { margin: 0.25rem 0 0; font-size: 0.85rem; color: var(--text-secondary); }
    .header-actions { display: flex; gap: 0.5rem; align-items: center; }
    .filters-bar { display: flex; gap: 1rem; margin-bottom: 1rem; flex-wrap: wrap; }
    .filter-badges { display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }
    .badge--filter { cursor: pointer; border: 2px solid transparent; font-family: inherit;
                     transition: box-shadow .12s, opacity .12s; }
    .badge--filter:not(.badge--vente):not(.badge--achat) { background: var(--neutral-bg); color: var(--text-primary); }
    .badge--filter:not(.badge--filter-active) { opacity: 0.72; }
    .badge--filter.badge--filter-active { opacity: 1; font-weight: 600; box-shadow: 0 0 0 2px color-mix(in srgb, var(--primary) 20%, transparent); }
    .badge--filter:hover { opacity: 1; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .table tbody tr:hover { background: var(--bg-hover); }
    .text-right { text-align: right !important; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .empty-state { text-align: center; padding: 3rem 1rem; color: var(--text-secondary); }
    .empty-icon { font-size: 3rem; margin-bottom: 1rem; }
    .badge { padding: 0.25rem 0.6rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500; }
    .badge--vente { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--achat { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--brouillon { background: var(--neutral-bg); color: var(--text-secondary); }
    .badge--emise { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--payee { background: var(--success-bg); color: var(--success); }
    .badge--annulee { background: var(--danger-bg); color: var(--danger); }
    .badge--retard { background: var(--danger-bg); color: var(--danger); margin-left: 0.3rem; }
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .actions { white-space: nowrap; display: flex; gap: 0.35rem; flex-wrap: wrap; }
    .btn { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; font-size: 0.875rem;
           font-weight: 500; transition: opacity .15s; display: inline-flex; align-items: center; gap: .4rem;
           text-decoration: none; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-primary:hover:not(:disabled) { background: var(--primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-secondary:hover:not(:disabled) { background: var(--border-light); }
    .btn-success { background: var(--success); color: var(--on-primary); }
    .btn-danger { background: var(--danger); color: var(--on-primary); }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.78rem; }
    .btn-icon { font-weight: 700; }
    .alert-error { padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger);
                   border-radius: 4px; font-size: 0.875rem; color: var(--danger); }
    .page-alert { margin-bottom: 1rem; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; }
    .modal--facturx { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
                      background: var(--bg-card); border-radius: 4px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
                      width: min(520px, 96vw); max-height: 80vh; display: flex; flex-direction: column; z-index: 101; }
    .modal-header { display: flex; justify-content: space-between; align-items: center;
                    padding: 1.25rem 1.5rem; border-bottom: 1px solid var(--neutral-bg); }
    .modal-header h2 { margin: 0; font-size: 1.05rem; font-weight: 700; }
    .modal-close { background: none; border: none; font-size: 1.2rem; cursor: pointer; color: var(--text-tertiary); }
    .modal-body { padding: 1.5rem; overflow-y: auto; flex: 1; font-size: 0.875rem; }
    .modal-footer { padding: 1rem 1.5rem; border-top: 1px solid var(--neutral-bg); display: flex; justify-content: flex-end; }
    .facturx-list { margin: 0.75rem 0; padding-left: 1.25rem; color: var(--danger); }
    .facturx-list li { margin-bottom: 0.3rem; }
    .facturx-hint { color: var(--text-secondary); font-size: 0.8rem; }
    @media (max-width: 760px) {
      .page-header { flex-direction: column; }
      .page-header .btn { width: 100%; }
      .card { padding: 1rem; overflow-x: auto; -webkit-overflow-scrolling: touch; }
      .data-table { min-width: 860px; }
      .pagination { flex-direction: column; }
    }
  `],
})
export class FacturesPage implements OnInit {
  private rapportsApi    = inject(RapportsApiService);
  private facturationApi = inject(FacturationApiService);
  private tresorerieApi  = inject(TresorerieApiService);
  private comptaApi      = inject(ComptaApiService);
  private destroyRef     = inject(DestroyRef);

  factures = signal<Facture[]>([]);
  total    = signal(0);
  skip     = signal(0);
  typeFilter   = signal('');
  statutFilter = signal('');
  pageMessage  = signal('');
  pdfLoadingId = signal<number | null>(null);

  tiers           = signal<Tiers[]>([]);
  tauxTVA         = signal<TauxTVA[]>([]);
  comptesBancaires = signal<CompteBancaire[]>([]);
  articles        = signal<Article[]>([]);

  showForm                  = signal(false);
  factureEnEdition          = signal<Facture | null>(null);
  avoirFacture              = signal<Facture | null>(null);
  selectedFactureForPaiement = signal<Facture | null>(null);
  pjFacture                 = signal<Facture | null>(null);
  facturxManquants          = signal<string[] | null>(null);
  facturxLoadingId          = signal<number | null>(null);

  readonly limit = 20;
  readonly exportFormats: ExportFormat[] = ['xlsx', 'csv'];

  exportFacturesFn = (format: ExportFormat) =>
    this.rapportsApi.exportFactures({
      type: this.typeFilter() || undefined,
      statut: this.statutFilter() || undefined,
      format,
    });

  ngOnInit(): void {
    this.load();
    forkJoin({
      tiers: this.facturationApi.getTiers(0, 200),
      tva: this.comptaApi.getTauxTVA(),
      comptesBancaires: this.tresorerieApi.getComptesBancaires(),
      articles: this.facturationApi.getArticles({ limit: 200, actif: true }),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(({ tiers, tva, comptesBancaires, articles }) => {
        this.tiers.set(tiers.data);
        this.tauxTVA.set(tva);
        this.comptesBancaires.set(comptesBancaires);
        this.articles.set(articles.data);
      });
  }

  load(): void {
    this.facturationApi.getFactures(this.skip(), this.limit, this.typeFilter() || undefined, this.statutFilter() || undefined)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(r => { this.factures.set(r.data); this.total.set(r.meta.total); });
  }

  setTypeFilter(value: string): void { this.typeFilter.set(value); this.skip.set(0); this.load(); }
  setStatutFilter(value: string): void { this.statutFilter.set(value); this.skip.set(0); this.load(); }
  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }

  emettre(f: Facture): void {
    this.facturationApi.emettreFacture(f.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe(() => this.load());
  }

  enRetard(f: Facture): boolean {
    return f.statut === 'EMISE' && !!f.date_echeance && new Date(f.date_echeance) < new Date();
  }

  canDownloadPdf(f: Facture): boolean { return f.statut !== 'ANNULEE'; }

  nouvelle(): void { this.factureEnEdition.set(null); this.showForm.set(true); }
  modifier(f: Facture): void { this.factureEnEdition.set(f); this.showForm.set(true); }
  fermerForm(): void { this.showForm.set(false); this.factureEnEdition.set(null); }

  supprimer(f: Facture): void {
    if (!confirm(`Supprimer le brouillon ${f.numero} ? Cette action est définitive.`)) return;
    this.facturationApi.deleteFacture(f.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: () => { this.pageMessage.set(`Brouillon ${f.numero} supprimé.`); this.load(); },
      error: (err: any) => this.pageMessage.set(err?.error?.message ?? 'Suppression impossible.'),
    });
  }

  openPaiementModal(f: Facture): void { this.selectedFactureForPaiement.set(f); }

  onAvoirSaved(message: string): void { this.pageMessage.set(message); this.load(); }

  downloadPdf(f: Facture): void {
    this.pageMessage.set('');
    this.pdfLoadingId.set(f.id);
    this.facturationApi.downloadFacturePdf(f.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `${f.numero}.pdf`;
        link.click();
        URL.revokeObjectURL(url);
        this.pdfLoadingId.set(null);
      },
      error: (err: unknown) => {
        this.pdfLoadingId.set(null);
        const blob = (err as { error?: Blob })?.error;
        if (blob instanceof Blob) {
          blob.text().then((text) => {
            try { this.pageMessage.set(JSON.parse(text).message ?? 'Impossible de télécharger le PDF.'); }
            catch { this.pageMessage.set('Impossible de télécharger le PDF.'); }
          });
        } else {
          this.pageMessage.set('Impossible de télécharger le PDF.');
        }
      },
    });
  }

  exportFacturX(f: Facture): void {
    this.pageMessage.set('');
    this.facturxLoadingId.set(f.id);
    this.facturationApi.verifierFacturX(f.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: (verif) => {
        if (!verif.conforme) {
          this.facturxLoadingId.set(null);
          this.facturxManquants.set(verif.champs_manquants);
          return;
        }
        this.facturationApi.downloadFacturX(f.id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
          next: (blob) => {
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `facturx-${f.numero}.pdf`;
            link.click();
            URL.revokeObjectURL(url);
            this.facturxLoadingId.set(null);
          },
          error: () => {
            this.facturxLoadingId.set(null);
            this.pageMessage.set('Impossible de générer le Factur-X.');
          },
        });
      },
      error: (err: unknown) => {
        this.facturxLoadingId.set(null);
        this.pageMessage.set(getApiErrorMessage(err, 'Vérification Factur-X impossible.'));
      },
    });
  }

  statutBadge(statut: string): string {
    const map: Record<string, string> = {
      BROUILLON: 'badge--brouillon', EMISE: 'badge--emise',
      PAYEE: 'badge--payee', ANNULEE: 'badge--annulee',
    };
    return map[statut] ?? '';
  }
}
