import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { MontantPipe } from '../../shared/devise/montant.pipe';
import { DatePipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import {
  FactureRetardInfo, RelanceClient, RelanceStatut, TemplatesRelanceResponse, Tiers,
} from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

type Onglet = 'retard' | 'historique';

@Component({
  selector: 'app-relances',
  standalone: true,
  imports: [MontantPipe, DatePipe, NgClass, FormsModule],
  template: `
    <div class="page-header">
      <div>
        <h1>Relances clients</h1>
        <p class="subtitle">Suivi des factures en retard et historique des relances</p>
      </div>
    </div>

    <div class="tabs">
      <button class="tab" [class.tab--active]="onglet() === 'retard'" (click)="onglet.set('retard')">Factures en retard</button>
      <button class="tab" [class.tab--active]="onglet() === 'historique'" (click)="activerHistorique()">Historique relances</button>
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }
    @if (success()) {
      <div class="alert-success">{{ success() }}</div>
    }
    @if (templates() && !templates()!.smtp_configured) {
      <div class="alert-warning">
        ⚠️ Serveur email non configuré — les envois de relance sont désactivés.
        Configurez le serveur SMTP dans les paramètres du backend.
      </div>
    }

    <!-- ── Onglet factures en retard ─────────────────────────────────────── -->
    @if (onglet() === 'retard') {
      <div class="card mb-4">
        <div class="filters">
          <div class="form-group">
            <label>En retard depuis (jours)</label>
            <input class="form-control jours" type="number" min="0" [(ngModel)]="joursRetard" (change)="loadRetard()" />
          </div>
          <div class="form-group form-group--actions">
            <button class="btn btn-primary" (click)="loadRetard()" [disabled]="loading()">Actualiser</button>
            @if (selection().length > 0) {
              <button class="btn btn-danger" (click)="relancerSelection()"
                      [disabled]="sending() || !smtpOk()"
                      [title]="smtpOk() ? '' : 'Configurez le serveur email dans Paramètres'">
                Relancer la sélection ({{ selection().length }})
              </button>
            }
          </div>
        </div>
      </div>

      <div class="card">
        @if (loading()) {
          <p class="empty-row">Chargement…</p>
        } @else if (facturesRetard().length === 0) {
          <p class="empty-row">Aucune facture en retard. 🎉</p>
        } @else {
          <table class="data-table">
            <thead>
            <tr>
              <th></th>
              <th>Tiers</th>
              <th>Facture</th>
              <th class="num">Montant TTC</th>
              <th>Échéance</th>
              <th class="num">Retard</th>
              <th class="num">Relances</th>
              <th>Niveau suggéré</th>
              <th>Actions</th>
            </tr>
            </thead>
            <tbody>
              @for (f of facturesRetard(); track f.facture_id) {
                <tr>
                  <td><input type="checkbox" [checked]="estSelectionne(f)" (change)="toggleSelection(f)" /></td>
                  <td>{{ f.tiers_nom }}</td>
                  <td class="mono">{{ f.numero }}</td>
                  <td class="num">{{ f.montant_ttc | montant }}</td>
                  <td>{{ f.date_echeance | date:'dd/MM/yyyy' }}</td>
                  <td class="num"><span class="retard">{{ f.jours_retard }} j</span></td>
                  <td class="num">{{ f.nb_relances_anterieures }}</td>
                  <td><span class="badge" [ngClass]="'badge--niveau' + niveauSuggere(f)">Niveau {{ niveauSuggere(f) }}</span></td>
                  <td>
                    <button class="btn btn-primary btn-sm" (click)="ouvrirModale(f)"
                            [disabled]="!smtpOk()"
                            [title]="smtpOk() ? '' : 'Configurez le serveur email dans Paramètres'">
                      Relancer
                    </button>
                  </td>
                </tr>
              }
            </tbody>
          </table>
        }
      </div>
    }

    <!-- ── Onglet historique ─────────────────────────────────────────────── -->
    @if (onglet() === 'historique') {
      <div class="card mb-4">
        <div class="filters">
          <div class="form-group">
            <label>Tiers</label>
            <select class="form-control" [(ngModel)]="filtres.tiers_id" (ngModelChange)="loadHistorique()">
              <option [ngValue]="undefined">Tous</option>
              @for (t of tiers(); track t.id) {
                <option [ngValue]="t.id">{{ t.raison_sociale }}</option>
              }
            </select>
          </div>
          <div class="form-group">
            <label>Statut</label>
            <select class="form-control" [(ngModel)]="filtres.statut" (ngModelChange)="loadHistorique()">
              <option [ngValue]="undefined">Tous</option>
              <option value="ENVOYEE">Envoyée</option>
              <option value="ECHEC">Échec</option>
              <option value="IGNOREE">Ignorée</option>
            </select>
          </div>
          <div class="form-group">
            <label>Niveau</label>
            <select class="form-control" [(ngModel)]="filtres.niveau" (ngModelChange)="loadHistorique()">
              <option [ngValue]="undefined">Tous</option>
              <option [ngValue]="1">1 — amiable</option>
              <option [ngValue]="2">2 — ferme</option>
              <option [ngValue]="3">3 — mise en demeure</option>
            </select>
          </div>
        </div>
      </div>

      <div class="card">
        @if (loading()) {
          <p class="empty-row">Chargement…</p>
        } @else if (relances().length === 0) {
          <p class="empty-row">Aucune relance enregistrée.</p>
        } @else {
          <table class="data-table">
            <thead>
            <tr>
              <th>Date</th>
              <th>Tiers</th>
              <th>Facture</th>
              <th>Niveau</th>
              <th>Canal</th>
              <th>Statut</th>
              <th>Objet</th>
            </tr>
            </thead>
            <tbody>
              @for (r of relances(); track r.id) {
                <tr class="clickable" (click)="detail.set(r)">
                  <td>{{ r.date_relance | date:'dd/MM/yyyy HH:mm' }}</td>
                  <td>{{ tiersNom(r.tiers_id) }}</td>
                  <td>#{{ r.facture_id }}</td>
                  <td><span class="badge" [ngClass]="'badge--niveau' + r.niveau">{{ r.niveau }}</span></td>
                  <td>{{ r.canal }}</td>
                  <td><span class="badge" [ngClass]="statutBadge(r.statut)">{{ r.statut }}</span></td>
                  <td class="objet">{{ r.objet_email }}</td>
                </tr>
              }
            </tbody>
          </table>
        }
      </div>
    }

    <!-- ── Modale envoi relance ──────────────────────────────────────────── -->
    @if (modale(); as f) {
      <div class="modal-backdrop" (click)="modale.set(null)">
        <div class="modal" (click)="$event.stopPropagation()">
          <h2>Relancer — {{ f.numero }}</h2>
          <p class="modal-infos">
            {{ f.tiers_nom }} · {{ f.montant_ttc | montant }} ·
            échue le {{ f.date_echeance | date:'dd/MM/yyyy' }} ·
            <span class="retard">{{ f.jours_retard }} jours de retard</span>
          </p>

          <div class="form-group">
            <label>Niveau de relance</label>
            <div class="radio-row">
              <label><input type="radio" name="niveau" [value]="1" [(ngModel)]="envoi.niveau" (ngModelChange)="chargerTemplate()" /> 1 — amiable</label>
              <label><input type="radio" name="niveau" [value]="2" [(ngModel)]="envoi.niveau" (ngModelChange)="chargerTemplate()" /> 2 — ferme</label>
              <label><input type="radio" name="niveau" [value]="3" [(ngModel)]="envoi.niveau" (ngModelChange)="chargerTemplate()" /> 3 — mise en demeure</label>
            </div>
          </div>
          <div class="form-group">
            <label>Email destinataire *</label>
            <input class="form-control" type="email" [(ngModel)]="envoi.email" />
          </div>
          <div class="form-group">
            <label>Objet *</label>
            <input class="form-control" [(ngModel)]="envoi.objet" />
          </div>
          <div class="form-group">
            <label>Corps du message *</label>
            <textarea class="form-control corps" rows="9" [(ngModel)]="envoi.corps"></textarea>
          </div>

          @if (modaleError()) {
            <div class="alert-error">{{ modaleError() }}</div>
          }

          <div class="modal-footer">
            <button class="btn btn-secondary" (click)="chargerTemplate()">Charger template</button>
            <button class="btn btn-secondary" (click)="modale.set(null)">Annuler</button>
            <button class="btn btn-primary" (click)="envoyer()" [disabled]="sending() || !envoi.email || !envoi.objet || !envoi.corps">
              {{ sending() ? 'Envoi…' : 'Envoyer' }}
            </button>
          </div>
        </div>
      </div>
    }

    <!-- ── Modale détail relance ─────────────────────────────────────────── -->
    @if (detail(); as r) {
      <div class="modal-backdrop" (click)="detail.set(null)">
        <div class="modal" (click)="$event.stopPropagation()">
          <h2>Relance niveau {{ r.niveau }} — {{ r.date_relance | date:'dd/MM/yyyy HH:mm' }}</h2>
          <p>
            <span class="badge" [ngClass]="statutBadge(r.statut)">{{ r.statut }}</span>
            · {{ tiersNom(r.tiers_id) }} · {{ r.email_destinataire }}
          </p>
          <p><strong>{{ r.objet_email }}</strong></p>
          <pre class="corps-detail">{{ r.corps_email }}</pre>
          <div class="modal-footer">
            <button class="btn btn-secondary" (click)="detail.set(null)">Fermer</button>
          </div>
        </div>
      </div>
    }
  `,
  styles: [`
    .page-header { margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .tabs { display: flex; gap: 0.25rem; margin-bottom: 1rem; border-bottom: 2px solid var(--border-light); }
    .tab { border: none; background: none; padding: 0.6rem 1.1rem; cursor: pointer; font-weight: 600; color: var(--text-secondary); border-bottom: 2px solid transparent; margin-bottom: -2px; }
    .tab--active { color: var(--primary); border-bottom-color: var(--primary); }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); }
    .mb-4 { margin-bottom: 1rem; }
    .filters { display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: flex-end; }
    .form-group label { display: block; margin-bottom: 0.35rem; font-size: 0.8rem; font-weight: 600; }
    .form-control { border: 1px solid var(--border-color); border-radius: 4px; padding: 0.5rem 0.65rem; box-sizing: border-box; min-width: 150px; width: 100%; }
    .jours { max-width: 120px; }
    .corps { font-family: inherit; resize: vertical; }
    .form-group--actions { display: flex; gap: 0.5rem; align-items: center; }
    .radio-row { display: flex; gap: 1rem; padding: 0.4rem 0; flex-wrap: wrap; }
    .radio-row label { display: inline-flex; align-items: center; gap: 0.3rem; margin: 0; font-weight: 400; }
    .num { text-align: right !important; white-space: nowrap; }
    .mono { font-family: ui-monospace, monospace; font-size: 0.82rem; }
    .objet { max-width: 280px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .clickable { cursor: pointer; }
    .clickable:hover td { background: var(--bg-hover); }
    .retard { color: var(--danger); font-weight: 700; }
    .badge { padding: 0.2rem 0.55rem; border-radius: 4px; font-size: 0.72rem; font-weight: 600; }
    .badge--niveau1 { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--niveau2 { background: var(--primary-bg); color: var(--primary-dark); }
    .badge--niveau3 { background: var(--danger-bg); color: var(--danger); }
    .badge--envoyee { background: var(--success-bg); color: var(--success); }
    .badge--echec { background: var(--danger-bg); color: var(--danger); }
    .badge--ignoree { background: var(--neutral-bg); color: var(--text-secondary); }
    .btn { border: none; border-radius: 4px; padding: 0.5rem 1rem; cursor: pointer; font-weight: 500; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .btn-danger { background: var(--danger); color: var(--on-primary); }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.75rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); border-left: 4px solid var(--danger); color: var(--danger); border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--success-bg); border-left: 4px solid var(--success); color: var(--success); border-radius: 4px; }
    .alert-warning { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--primary-bg); border-left: 4px solid var(--primary); color: var(--primary-dark); border-radius: 4px; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); display: flex; align-items: center; justify-content: center; z-index: 50; padding: 1rem; }
    .modal { background: var(--bg-card); border-radius: 4px; padding: 1.5rem; width: 100%; max-width: 640px; max-height: 90vh; overflow-y: auto; }
    .modal h2 { margin: 0 0 0.5rem; font-size: 1.1rem; }
    .modal-infos { color: var(--text-secondary); font-size: 0.88rem; margin-bottom: 1rem; }
    .modal-footer { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 1rem; flex-wrap: wrap; }
    .corps-detail { background: var(--bg-hover); border-radius: 4px; padding: 1rem; white-space: pre-wrap; font-family: inherit; font-size: 0.85rem; }
    @media (max-width: 900px) {
      .card { overflow-x: auto; }
      .data-table { min-width: 760px; }
    }
  `],
})
export class RelancesPage implements OnInit {
  private facturationApi = inject(FacturationApiService);

  onglet = signal<Onglet>('retard');
  facturesRetard = signal<FactureRetardInfo[]>([]);
  relances = signal<RelanceClient[]>([]);
  tiers = signal<Tiers[]>([]);
  templates = signal<TemplatesRelanceResponse | null>(null);
  selection = signal<number[]>([]);
  modale = signal<FactureRetardInfo | null>(null);
  detail = signal<RelanceClient | null>(null);
  loading = signal(false);
  sending = signal(false);
  error = signal('');
  success = signal('');
  modaleError = signal('');

  joursRetard = 0;
  filtres: { tiers_id?: number; statut?: RelanceStatut; niveau?: number } = {};
  envoi = { niveau: 1, email: '', objet: '', corps: '' };

  smtpOk = computed(() => this.templates()?.smtp_configured ?? false);

  ngOnInit(): void {
    this.facturationApi.getTemplatesRelance().subscribe({ next: (t) => this.templates.set(t), error: () => {} });
    this.facturationApi.getTiers(0, 200).subscribe({ next: (t) => this.tiers.set(t.data), error: () => {} });
    this.loadRetard();
  }

  tiersNom(tiersId: number): string {
    return this.tiers().find(t => t.id === tiersId)?.raison_sociale ?? `#${tiersId}`;
  }

  niveauSuggere(f: FactureRetardInfo): number {
    return Math.min(f.nb_relances_anterieures + 1, 3);
  }

  statutBadge(statut: RelanceStatut): string {
    switch (statut) {
      case 'ENVOYEE': return 'badge--envoyee';
      case 'ECHEC': return 'badge--echec';
      default: return 'badge--ignoree';
    }
  }

  loadRetard(): void {
    this.loading.set(true);
    this.error.set('');
    this.selection.set([]);
    this.facturationApi.getFacturesEnRetard(Number(this.joursRetard) || 0).subscribe({
      next: (data) => {
        this.facturesRetard.set([...data].sort((a, b) => b.jours_retard - a.jours_retard));
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les factures en retard.'));
        this.loading.set(false);
      },
    });
  }

  activerHistorique(): void {
    this.onglet.set('historique');
    this.loadHistorique();
  }

  loadHistorique(): void {
    this.loading.set(true);
    this.error.set('');
    this.facturationApi.getRelances({
      limit: 100,
      tiers_id: this.filtres.tiers_id,
      statut: this.filtres.statut,
      niveau: this.filtres.niveau,
    }).subscribe({
      next: (res: any) => {
        this.relances.set(res.data);
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, "Impossible de charger l'historique."));
        this.loading.set(false);
      },
    });
  }

  estSelectionne(f: FactureRetardInfo): boolean {
    return this.selection().includes(f.facture_id);
  }

  toggleSelection(f: FactureRetardInfo): void {
    this.selection.update((sel) =>
      sel.includes(f.facture_id) ? sel.filter(id => id !== f.facture_id) : [...sel, f.facture_id],
    );
  }

  ouvrirModale(f: FactureRetardInfo): void {
    this.modale.set(f);
    this.modaleError.set('');
    this.envoi = {
      niveau: this.niveauSuggere(f),
      email: f.tiers_email ?? '',
      objet: '',
      corps: '',
    };
    this.chargerTemplate();
  }

  chargerTemplate(): void {
    const f = this.modale();
    const tpl = this.templates()?.templates[String(this.envoi.niveau)];
    if (!f || !tpl) return;
    const contexte: Record<string, string> = {
      numero: f.numero,
      montant_ttc: Number(f.montant_ttc).toFixed(2),
      date_echeance: new Date(f.date_echeance).toLocaleDateString('fr-FR'),
    };
    const remplir = (texte: string) =>
      texte.replace(/\{(\w+)\}/g, (m, cle) => contexte[cle] ?? m);
    this.envoi.objet = remplir(tpl.objet);
    this.envoi.corps = remplir(tpl.corps);
  }

  envoyer(): void {
    const f = this.modale();
    if (!f) return;
    this.sending.set(true);
    this.modaleError.set('');
    this.facturationApi.envoyerRelance({
      facture_id: f.facture_id,
      niveau: this.envoi.niveau,
      email_destinataire: this.envoi.email,
      objet_email: this.envoi.objet,
      corps_email: this.envoi.corps,
    }).subscribe({
      next: (relance) => {
        this.sending.set(false);
        this.modale.set(null);
        this.success.set(
          relance.statut === 'ENVOYEE'
            ? `Relance niveau ${relance.niveau} envoyée à ${relance.email_destinataire}.`
            : `Relance tracée mais l'envoi a échoué (statut ECHEC).`,
        );
        this.loadRetard();
      },
      error: (err: any) => {
        this.sending.set(false);
        this.modaleError.set(getApiErrorMessage(err, "Envoi impossible."));
      },
    });
  }

  relancerSelection(): void {
    const ids = this.selection();
    if (ids.length === 0) return;
    if (!confirm(`Envoyer une relance (template du niveau suggéré) pour ${ids.length} facture(s) ?`)) return;
    this.sending.set(true);
    this.error.set('');

    const factures = this.facturesRetard().filter(f => ids.includes(f.facture_id));
    let restant = factures.length;
    let echecs = 0;

    for (const f of factures) {
      this.facturationApi.envoyerRelance({ facture_id: f.facture_id, niveau: this.niveauSuggere(f) }).subscribe({
        next: (r: any) => {
          if (r.statut !== 'ENVOYEE') echecs++;
          if (--restant === 0) this.finBatch(factures.length, echecs);
        },
        error: () => {
          echecs++;
          if (--restant === 0) this.finBatch(factures.length, echecs);
        },
      });
    }
  }

  private finBatch(total: number, echecs: number): void {
    this.sending.set(false);
    this.success.set(`${total - echecs}/${total} relance(s) envoyée(s)${echecs ? ` — ${echecs} échec(s)` : ''}.`);
    this.loadRetard();
  }
}
