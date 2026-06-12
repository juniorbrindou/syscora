import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DecimalPipe } from '@angular/common';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { AuthService } from '../../services/auth.service';
import { SearchableSelectComponent } from '../../components/ui/searchable-select';
import { CompteGeneral, LigneNonLettree } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-lettrage',
  standalone: true,
  imports: [FormsModule, DecimalPipe, SearchableSelectComponent],
  template: `
    <div class="page-header">
      <div>
        <h1>Lettrage comptable</h1>
        <p class="subtitle">Rapprochement des écritures sur un compte général</p>
      </div>
    </div>

    @if (error()) {
      <div class="alert-error">{{ error() }}</div>
    }
    @if (success()) {
      <div class="alert-success">{{ success() }}</div>
    }

    <div class="card filters">
      <div class="form-row">
        <div class="form-group flex-2">
          <label>Compte général</label>
          <app-searchable-select
            [options]="compteOptions()"
            placeholder="— Sélectionner un compte —"
            searchPlaceholder="Rechercher un compte…"
            [allowClear]="true"
            [(ngModel)]="selectedCompteId"
            (ngModelChange)="onCompteChange($event)">
          </app-searchable-select>
        </div>
        <div class="form-group">
          <label>Affichage</label>
          <select class="form-control" [(ngModel)]="filterMode" (ngModelChange)="setFilterMode($event)">
            <option value="non">Non lettrées</option>
            <option value="lettrees">Lettrées</option>
            <option value="all">Toutes</option>
          </select>
        </div>
      </div>
    </div>

    @if (selectedCompteId) {
      <div class="card">
        @if (loading()) {
          <p class="empty">Chargement des lignes…</p>
        } @else if (lignes().length === 0) {
          <p class="empty">Aucune ligne pour ce filtre.</p>
        } @else {
          @if (canWrite()) {
            <div class="toolbar">
              <span>{{ selectedIds().size }} ligne(s) sélectionnée(s)</span>
              <div class="toolbar-actions">
                <button class="btn btn-primary btn-sm" (click)="lettrer()" [disabled]="selectedIds().size < 2 || saving()">
                  Lettrer la sélection
                </button>
                @if (lettreToDelete()) {
                  <button class="btn btn-secondary btn-sm" (click)="delettrer(lettreToDelete()!)" [disabled]="saving()">
                    Délettrer « {{ lettreToDelete() }} »
                  </button>
                }
              </div>
            </div>
          }
          <table class="table">
            <thead>
              <tr>
                @if (canWrite()) { <th></th> }
                <th>Réf.</th>
                <th>Date</th>
                <th>Libellé</th>
                <th class="text-right">Débit</th>
                <th class="text-right">Crédit</th>
                <th class="text-right">Solde</th>
                <th>Lettre</th>
              </tr>
            </thead>
            <tbody>
              @for (l of lignes(); track l.id) {
                <tr [class.row-selected]="selectedIds().has(l.id)">
                  @if (canWrite()) {
                    <td>
                      @if (!l.lettre) {
                        <input type="checkbox" [checked]="selectedIds().has(l.id)" (change)="toggleLine(l.id)" />
                      }
                    </td>
                  }
                  <td class="mono">{{ l.ecriture_reference }}</td>
                  <td>{{ l.ecriture_date }}</td>
                  <td>{{ l.libelle || '—' }}</td>
                  <td class="text-right">{{ l.debit | number:'1.2-2' }}</td>
                  <td class="text-right">{{ l.credit | number:'1.2-2' }}</td>
                  <td class="text-right">{{ l.solde | number:'1.2-2' }}</td>
                  <td>
                    @if (l.lettre) {
                      <button type="button" class="lettre-badge" (click)="selectLettre(l.lettre!)">{{ l.lettre }}</button>
                    } @else {
                      —
                    }
                  </td>
                </tr>
              }
            </tbody>
          </table>
        }
      </div>
    }
  `,
  styles: [`
    .page-header { margin-bottom: 1rem; }
    .subtitle { margin: 0.35rem 0 0; color: #6b7280; font-size: 0.85rem; }
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); margin-bottom: 1rem; }
    .form-row { display: flex; gap: 1rem; flex-wrap: wrap; }
    .form-group { flex: 1; min-width: 180px; display: flex; flex-direction: column; gap: 0.35rem; }
    .flex-2 { flex: 2; min-width: 280px; }
    .form-group label { font-size: 0.8rem; font-weight: 600; }
    .form-control { border: 1px solid #d1d5db; border-radius: 6px; padding: 0.5rem 0.65rem; width: 100%; box-sizing: border-box; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.65rem; border-bottom: 1px solid #f3f4f6; text-align: left; }
    .table th { font-size: 0.75rem; text-transform: uppercase; color: #6b7280; }
    .text-right { text-align: right !important; }
    .mono { font-family: monospace; font-size: 0.8rem; }
    .toolbar { display: flex; justify-content: space-between; align-items: center; gap: 1rem; margin-bottom: 0.75rem; flex-wrap: wrap; }
    .toolbar-actions { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .btn { padding: 0.45rem 0.9rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.875rem; }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.78rem; }
    .btn-primary { background: #6366f1; color: white; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .lettre-badge { background: #dbeafe; color: #1e40af; border: none; border-radius: 4px; padding: 0.15rem 0.45rem; cursor: pointer; font-weight: 600; font-size: 0.75rem; }
    .row-selected { background: #f5f3ff; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #fee2e2; border-left: 4px solid #ef4444; color: #991b1b; border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: #d1fae5; border-left: 4px solid #22c55e; color: #065f46; border-radius: 4px; }
    .empty { color: #6b7280; text-align: center; padding: 1.5rem; }
  `],
})
export class LettragePage implements OnInit {
  private comptaApi = inject(ComptaApiService);
  private auth = inject(AuthService);

  comptes = signal<CompteGeneral[]>([]);
  lignes = signal<LigneNonLettree[]>([]);
  selectedCompteId: number | null = null;
  filterMode: 'non' | 'lettrees' | 'all' = 'non';
  selectedIds = signal<Set<number>>(new Set());
  lettreToDelete = signal<string | null>(null);
  loading = signal(false);
  saving = signal(false);
  error = signal('');
  success = signal('');

  compteOptions = computed(() =>
    this.comptes().map(c => ({
      value: c.id,
      label: `${c.numero} — ${c.libelle}`,
      sub: c.type,
    }))
  );

  canWrite = computed(() => {
    const u = this.auth.user();
    return u?.role === 'admin' || u?.permissions?.includes('grand_livre.write');
  });

  ngOnInit(): void {
    this.comptaApi.getComptesGeneraux({ limit: 500 }).subscribe({
      next: (res: any) => this.comptes.set(res.data),
    });
  }

  onCompteChange(id: number | null): void {
    this.selectedCompteId = id;
    this.selectedIds.set(new Set());
    this.lettreToDelete.set(null);
    if (id) this.loadLignes();
    else this.lignes.set([]);
  }

  setFilterMode(mode: 'non' | 'lettrees' | 'all'): void {
    this.filterMode = mode;
    this.selectedIds.set(new Set());
    if (this.selectedCompteId) this.loadLignes();
  }

  loadLignes(): void {
    const compteId = this.selectedCompteId;
    if (!compteId) return;
    this.loading.set(true);
    this.error.set('');
    const mode = this.filterMode;
    this.comptaApi.getLignesNonLettrees(compteId, 0, 200, mode !== 'non').subscribe({
      next: (res: any) => {
        let data = res.data;
        if (mode === 'non') data = data.filter((l: any) => !l.lettre);
        if (mode === 'lettrees') data = data.filter((l: any) => !!l.lettre);
        this.lignes.set(data);
        this.loading.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les lignes.'));
        this.loading.set(false);
      },
    });
  }

  toggleLine(id: number): void {
    this.selectedIds.update(set => {
      const next = new Set(set);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  selectLettre(lettre: string): void {
    this.lettreToDelete.set(this.lettreToDelete() === lettre ? null : lettre);
  }

  lettrer(): void {
    const compteId = this.selectedCompteId;
    if (!compteId || this.selectedIds().size < 2) return;
    this.saving.set(true);
    this.error.set('');
    this.comptaApi.creerLettrage({ compte_id: compteId, ligne_ids: [...this.selectedIds()] }).subscribe({
      next: (r: any) => {
        this.success.set(`Lettrage « ${r.lettre} » créé (${r.nb_lignes} lignes).`);
        this.selectedIds.set(new Set());
        this.loadLignes();
        this.saving.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Lettrage impossible.'));
        this.saving.set(false);
      },
    });
  }

  delettrer(lettre: string): void {
    const compteId = this.selectedCompteId;
    if (!compteId) return;
    this.saving.set(true);
    this.comptaApi.supprimerLettrage(compteId, lettre).subscribe({
      next: () => {
        this.success.set(`Lettrage « ${lettre} » supprimé.`);
        this.lettreToDelete.set(null);
        this.loadLignes();
        this.saving.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Délettrage impossible.'));
        this.saving.set(false);
      },
    });
  }
}
