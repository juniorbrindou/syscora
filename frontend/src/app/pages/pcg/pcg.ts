import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { AuthService } from '../../services/auth.service';
import {
  ClasseComptable, CompteGeneral, PlanComptableCode, PlanComptableInfo, TauxTVA, TypeCompteGeneral,
} from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

interface CompteTreeNode extends CompteGeneral {
  children: CompteTreeNode[];
}

@Component({
  selector: 'app-pcg',
  standalone: true,
  imports: [FormsModule, NgTemplateOutlet],
  template: `
    <div class="page-header">
      <div>
        <h1>Plan comptable général</h1>
        @if (plan()) {
          <p class="subtitle">Plan actif : <strong>{{ plan()!.plan }}</strong> — {{ plan()!.libelle }}</p>
        }
      </div>
      <div class="header-actions">
        @if (canWrite()) {
          <select class="form-control plan-select" [ngModel]="pendingPlan" (ngModelChange)="onPlanSelect($event)">
            <option [ngValue]="null">Changer de plan…</option>
            <option value="PCG">PCG (France)</option>
            <option value="SYSCOHADA">SYSCOHADA (OHADA)</option>
          </select>
          <button class="btn btn-primary" (click)="openCompteForm()">+ Nouveau compte</button>
        }
        <input class="form-control search" placeholder="Rechercher…" [ngModel]="search" (ngModelChange)="onSearch($event)" />
      </div>
    </div>

    @if (error()) { <div class="alert-error">{{ error() }}</div> }
    @if (success()) { <div class="alert-success">{{ success() }}</div> }

    @if (canWrite()) {
      <div class="card tva-card">
        <div class="section-head">
          <h2>Taux de TVA</h2>
          <button class="btn btn-secondary btn-sm" (click)="showTvaForm.update(v => !v)">+ Ajouter</button>
        </div>
        @if (showTvaForm()) {
          <div class="inline-form">
            <input class="form-control" placeholder="Libellé" [(ngModel)]="tvaForm.libelle" />
            <input class="form-control" type="number" step="0.01" placeholder="Taux %" [(ngModel)]="tvaForm.taux" />
            <button class="btn btn-primary btn-sm" (click)="saveTva()" [disabled]="saving()">Créer</button>
          </div>
        }
        <div class="tva-list">
          @for (t of tauxTva(); track t.id) {
            <span class="tva-chip">{{ t.libelle }} ({{ t.taux }} %)</span>
          }
        </div>
      </div>
    }

    <div class="card">
      @if (loading()) {
        <p class="empty">Chargement…</p>
      } @else {
        <div class="tree">
          @for (classe of classes(); track classe.id) {
            <details [open]="true" class="classe">
              <summary>
                <span class="classe-num">Classe {{ classe.numero }}</span>
                <span>{{ classe.libelle }}</span>
              </summary>
              <div class="comptes">
                @for (node of treeByClasse(classe.id); track node.id) {
                  <ng-container *ngTemplateOutlet="compteNode; context: { $implicit: node, depth: 0 }"></ng-container>
                }
              </div>
            </details>
          }
        </div>
      }
    </div>

    <ng-template #compteNode let-node let-depth="depth">
      <div class="compte-row" [style.paddingLeft.px]="12 + depth * 16">
        <div class="compte-left">
          <span class="numero">{{ node.numero }}</span>
          <span class="libelle">{{ node.libelle }}</span>
        </div>
        <div class="compte-right">
          <span class="badge">{{ node.type }}</span>
          @if (canWrite()) {
            <button class="btn-link" (click)="editCompte(node)">Modifier</button>
          }
        </div>
      </div>
      @for (child of node.children; track child.id) {
        <ng-container *ngTemplateOutlet="compteNode; context: { $implicit: child, depth: depth + 1 }"></ng-container>
      }
    </ng-template>

    @if (showCompteForm()) {
      <div class="modal-backdrop" (click)="closeCompteForm()"></div>
      <div class="modal">
        <h2>{{ editCompteId() ? 'Modifier' : 'Nouveau' }} compte</h2>
        @if (!editCompteId()) {
          <div class="form-group"><label>Numéro *</label><input class="form-control" [(ngModel)]="compteForm.numero" /></div>
          <div class="form-group">
            <label>Classe *</label>
            <select class="form-control" [(ngModel)]="compteForm.classe_id">
              @for (c of classes(); track c.id) { <option [ngValue]="c.id">Classe {{ c.numero }} — {{ c.libelle }}</option> }
            </select>
          </div>
        }
        <div class="form-group"><label>Libellé *</label><input class="form-control" [(ngModel)]="compteForm.libelle" /></div>
        <div class="form-group">
          <label>Type *</label>
          <select class="form-control" [(ngModel)]="compteForm.type">
            @for (t of typeOptions; track t) { <option [value]="t">{{ t }}</option> }
          </select>
        </div>
        <label class="checkbox"><input type="checkbox" [(ngModel)]="compteForm.is_active" /> Actif</label>
        <div class="modal-actions">
          <button class="btn btn-secondary" (click)="closeCompteForm()">Annuler</button>
          <button class="btn btn-primary" (click)="saveCompte()" [disabled]="saving()">Enregistrer</button>
        </div>
      </div>
    }
  `,
  styles: [`
    .page-header { display: flex; justify-content: space-between; gap: 1rem; margin-bottom: 1rem; flex-wrap: wrap; }
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .header-actions { display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }
    .plan-select, .search { min-width: 160px; }
    .form-control { border: 1px solid var(--border-color); border-radius: 4px; padding: 0.5rem 0.65rem; }
    .card { background: var(--bg-card); border-radius: 4px; padding: 1rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); margin-bottom: 1rem; }
    .tree { display: flex; flex-direction: column; gap: 0.75rem; }
    .classe { border: 1px solid var(--border-light); border-radius: 4px; overflow: hidden; }
    .classe summary { cursor: pointer; padding: 0.7rem 0.9rem; background: var(--bg-hover); list-style: none; display: flex; gap: 0.5rem; }
    .classe-num { font-weight: 700; }
    .compte-row { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; padding: 0.45rem 0.9rem; border-top: 1px solid var(--neutral-bg); }
    .compte-left { display: flex; gap: 0.5rem; min-width: 0; }
    .numero { font-family: monospace; font-weight: 600; }
    .libelle { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .badge { padding: 0.15rem 0.4rem; border-radius: 4px; background: var(--primary-bg); color: #4338ca; font-size: 0.7rem; }
    .compte-right { display: flex; align-items: center; gap: 0.5rem; }
    .btn-link { background: none; border: none; color: var(--primary); cursor: pointer; font-size: 0.78rem; }
    .btn { padding: 0.45rem 0.85rem; border-radius: 4px; border: none; cursor: pointer; }
    .btn-sm { padding: 0.3rem 0.6rem; font-size: 0.78rem; }
    .btn-primary { background: var(--primary); color: var(--on-primary); }
    .btn-secondary { background: var(--neutral-bg); color: var(--text-primary); }
    .section-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; }
    .section-head h2 { margin: 0; font-size: 1rem; }
    .inline-form { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.75rem; }
    .tva-list { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .tva-chip { background: var(--neutral-bg); padding: 0.25rem 0.55rem; border-radius: 4px; font-size: 0.78rem; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.4); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%,-50%); background: var(--bg-card); padding: 1.25rem; border-radius: 4px; z-index: 101; width: min(440px,94vw); display: flex; flex-direction: column; gap: 0.65rem; }
    .form-group label { display: block; font-size: 0.8rem; font-weight: 600; margin-bottom: 0.25rem; }
    .checkbox { display: flex; align-items: center; gap: 0.4rem; font-size: 0.85rem; }
    .modal-actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .alert-error { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--danger-bg); color: var(--danger); border-radius: 4px; }
    .alert-success { margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--success-bg); color: var(--success); border-radius: 4px; }
    .empty { text-align: center; color: var(--text-secondary); padding: 1rem; }
  `],
})
export class PcgPage implements OnInit {
  private comptaApi = inject(ComptaApiService);
  private auth = inject(AuthService);

  plan = signal<PlanComptableInfo | null>(null);
  classes = signal<ClasseComptable[]>([]);
  comptes = signal<CompteGeneral[]>([]);
  tauxTva = signal<TauxTVA[]>([]);
  loading = signal(false);
  saving = signal(false);
  error = signal('');
  success = signal('');
  search = '';
  pendingPlan: PlanComptableCode | null = null;
  showCompteForm = signal(false);
  showTvaForm = signal(false);
  editCompteId = signal<number | null>(null);
  readonly typeOptions: TypeCompteGeneral[] = ['ACTIF', 'PASSIF', 'CHARGE', 'PRODUIT', 'BILAN'];
  compteForm = { numero: '', libelle: '', type: 'CHARGE' as TypeCompteGeneral, classe_id: 0, is_active: true };
  tvaForm = { libelle: '', taux: 20 };

  canWrite = computed(() => this.auth.user()?.role === 'admin');

  private trees = computed(() => {
    const map = new Map<number, CompteTreeNode>();
    for (const c of this.comptes()) {
      map.set(c.id, { ...c, children: [] });
    }
    const roots: CompteTreeNode[] = [];
    for (const c of this.comptes()) {
      const node = map.get(c.id)!;
      if (c.parent_id && map.has(c.parent_id)) map.get(c.parent_id)!.children.push(node);
      else roots.push(node);
    }
    return { map, roots };
  });

  ngOnInit(): void {
    this.loadHeader();
    this.loadTree();
    this.comptaApi.getTauxTVA().subscribe(t => this.tauxTva.set(t));
  }

  treeByClasse(classeId: number): CompteTreeNode[] {
    return this.trees().roots.filter(n => n.classe_id === classeId);
  }

  loadHeader(): void {
    this.comptaApi.getPcgPlan().subscribe({ next: p => this.plan.set(p) });
  }

  loadTree(): void {
    this.loading.set(true);
    this.comptaApi.getClasses().subscribe({
      next: (classes) => {
        this.classes.set(classes);
        this.comptaApi.getComptesGeneraux({ limit: 500, search: this.search || undefined }).subscribe({
          next: (res: any) => { this.comptes.set(res.data); this.loading.set(false); },
          error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.loading.set(false); },
        });
      },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.loading.set(false); },
    });
  }

  onSearch(v: string): void { this.search = v; this.loadTree(); }

  onPlanSelect(plan: PlanComptableCode | null): void {
    if (!plan || plan === this.plan()?.plan) { this.pendingPlan = null; return; }
    if (!confirm(`Basculer vers le plan ${plan} ?`)) { this.pendingPlan = null; return; }
    this.saving.set(true);
    this.comptaApi.setPlanComptable({ plan }).subscribe({
      next: (p) => {
        this.plan.set(p);
        this.success.set(`Plan basculé vers ${p.plan}.`);
        this.pendingPlan = null;
        this.loadTree();
        this.saving.set(false);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Bascule impossible.'));
        this.pendingPlan = null;
        this.saving.set(false);
      },
    });
  }

  openCompteForm(): void {
    this.editCompteId.set(null);
    this.compteForm = { numero: '', libelle: '', type: 'CHARGE', classe_id: this.classes()[0]?.id ?? 0, is_active: true };
    this.showCompteForm.set(true);
  }

  editCompte(c: CompteGeneral): void {
    this.editCompteId.set(c.id);
    this.compteForm = { numero: c.numero, libelle: c.libelle, type: c.type, classe_id: c.classe_id, is_active: c.is_active };
    this.showCompteForm.set(true);
  }

  closeCompteForm(): void { this.showCompteForm.set(false); }

  saveCompte(): void {
    this.saving.set(true);
    const id = this.editCompteId();
    const obs = id
      ? this.comptaApi.updateCompteGeneral(id, { libelle: this.compteForm.libelle, type: this.compteForm.type, is_active: this.compteForm.is_active })
      : this.comptaApi.createCompteGeneral({ numero: this.compteForm.numero, libelle: this.compteForm.libelle, type: this.compteForm.type, classe_id: this.compteForm.classe_id });
    obs.subscribe({
      next: () => { this.loadTree(); this.closeCompteForm(); this.saving.set(false); },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.saving.set(false); },
    });
  }

  saveTva(): void {
    this.saving.set(true);
    this.comptaApi.createTauxTVA(this.tvaForm).subscribe({
      next: () => {
        this.comptaApi.getTauxTVA().subscribe(t => this.tauxTva.set(t));
        this.tvaForm = { libelle: '', taux: 20 };
        this.showTvaForm.set(false);
        this.saving.set(false);
      },
      error: (err: any) => { this.error.set(getApiErrorMessage(err)); this.saving.set(false); },
    });
  }
}
