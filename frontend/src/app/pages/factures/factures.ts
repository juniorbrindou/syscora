import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { DatePipe, DecimalPipe, NgClass } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { RapportsApiService } from '../../services/api/rapports-api.service';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { TresorerieApiService } from '../../services/api/tresorerie-api.service';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { ExportFormat, Facture, Tiers, TauxTVA, TiersCreateRequest, Paiement, CompteBancaire } from '../../models';
import { SearchableSelectComponent } from '../../components/ui/searchable-select';
import { ExportButtonComponent } from '../../shared/export-button/export-button';
import { getApiErrorMessage } from '../../utils/api-error';

interface LigneForm {
  designation: string;
  quantite: number;
  prix_unitaire_ht: number;
  taux_tva_id: number;
  montant_ht: number;
  montant_tva: number;
  montant_ttc: number;
}

@Component({
  selector: 'app-factures',
  standalone: true,
  imports: [DatePipe, DecimalPipe, NgClass, FormsModule, RouterLink, SearchableSelectComponent, ExportButtonComponent],
  template: `
    <!-- ── En-tête ─────────────────────────────────────────────── -->
    <div class="page-header">
      <div>
        <h1>Facturation</h1>
        <p class="subtitle">{{ total() }} facture(s) au total</p>
      </div>
      <div class="header-actions">
        <app-export-button [formats]="exportFormats" filename="factures" [exportFn]="exportFacturesFn" />
        <button class="btn btn-primary" (click)="openForm()">
          <span class="btn-icon">＋</span> Nouvelle facture
        </button>
      </div>
    </div>

    <!-- ── Filtres ─────────────────────────────────────────────── -->
    <div class="filters-bar">
      <div class="filter-badges" role="group" aria-label="Filtrer par type">
        <button type="button" class="badge badge--filter"
                [class.badge--filter-active]="typeFilter() === ''"
                (click)="setTypeFilter('')">Toutes</button>
        <button type="button" class="badge badge--vente badge--filter"
                [class.badge--filter-active]="typeFilter() === 'VENTE'"
                (click)="setTypeFilter('VENTE')">Ventes</button>
        <button type="button" class="badge badge--achat badge--filter"
                [class.badge--filter-active]="typeFilter() === 'ACHAT'"
                (click)="setTypeFilter('ACHAT')">Achats</button>
      </div>
      <div class="filter-badges" role="group" aria-label="Filtrer par statut">
        <button type="button" class="badge badge--filter"
                [class.badge--filter-active]="statutFilter() === ''"
                (click)="setStatutFilter('')">Tous statuts</button>
        <button type="button" class="badge badge--brouillon badge--filter"
                [class.badge--filter-active]="statutFilter() === 'BROUILLON'"
                (click)="setStatutFilter('BROUILLON')">Brouillon</button>
        <button type="button" class="badge badge--emise badge--filter"
                [class.badge--filter-active]="statutFilter() === 'EMISE'"
                (click)="setStatutFilter('EMISE')">Émises</button>
        <button type="button" class="badge badge--payee badge--filter"
                [class.badge--filter-active]="statutFilter() === 'PAYEE'"
                (click)="setStatutFilter('PAYEE')">Payées</button>
        <button type="button" class="badge badge--annulee badge--filter"
                [class.badge--filter-active]="statutFilter() === 'ANNULEE'"
                (click)="setStatutFilter('ANNULEE')">Annulées</button>
      </div>
    </div>

    @if (pageMessage()) {
      <div class="alert-error page-alert" role="alert">{{ pageMessage() }}</div>
    }

    <!-- ── Tableau ─────────────────────────────────────────────── -->
    <div class="card">
      @if (factures().length === 0) {
        <div class="empty-state">
          <div class="empty-icon">🧾</div>
          <p>Aucune facture trouvée.</p>
          <button class="btn btn-primary" (click)="openForm()">Créer la première facture</button>
        </div>
      } @else {
        <table class="table">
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
                <td class="text-right">{{ f.total_ht | number:'1.2-2' }} €</td>
                <td class="text-right">{{ f.total_tva | number:'1.2-2' }} €</td>
                <td class="text-right"><strong>{{ f.total_ttc | number:'1.2-2' }} €</strong></td>
                <td>
                  <span class="badge" [ngClass]="statutBadge(f.statut)">{{ f.statut }}</span>
                  @if (enRetard(f)) {
                    <span class="badge badge--retard">En retard</span>
                  }
                </td>
                <td class="actions">
                  @if (f.statut === 'BROUILLON') {
                    <button class="btn btn-success btn-sm" (click)="emettre(f)">Émettre</button>
                  }
                  @if (f.statut === 'EMISE' || f.statut === 'PAYEE') {
                    <button class="btn btn-secondary btn-sm" (click)="openPaiementModal(f)">
                      Paiements
                    </button>
                    <button class="btn btn-secondary btn-sm" (click)="openAvoirModal(f)">Créer un avoir</button>
                    <a class="btn btn-secondary btn-sm" [routerLink]="['/avoirs']" [queryParams]="{ facture_id: f.id }">Avoirs</a>
                    @if (enRetard(f)) {
                      <a class="btn btn-danger btn-sm" [routerLink]="['/relances']">Relancer</a>
                    }
                  }
                  @if (canDownloadPdf(f)) {
                    <button class="btn btn-secondary btn-sm" (click)="downloadPdf(f)" [disabled]="pdfLoadingId() === f.id">
                      @if (pdfLoadingId() === f.id) { … } @else { PDF }
                    </button>
                  }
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

    <!-- ── Modal : création d'avoir ─────────────────────────────── -->
    @if (showAvoirModal() && avoirFacture(); as fa) {
      <div class="modal-backdrop" (click)="closeAvoirModal()"></div>
      <div class="modal modal--avoir">
        <div class="modal-header">
          <h2>Créer un avoir — Facture {{ fa.numero }}</h2>
          <button class="modal-close" (click)="closeAvoirModal()">✕</button>
        </div>
        <div class="modal-body">
          @if (avoirError()) {
            <div class="alert-error">{{ avoirError() }}</div>
          }
          <div class="form-row">
            <div class="form-group">
              <label>Facture d'origine</label>
              <input type="text" class="form-control" [value]="fa.numero" disabled />
            </div>
            <div class="form-group">
              <label>Date de l'avoir *</label>
              <input type="date" class="form-control" [(ngModel)]="avoirForm.date_avoir" />
            </div>
          </div>
          <div class="form-group">
            <label>Motif *</label>
            <input type="text" class="form-control" [(ngModel)]="avoirForm.motif"
                   placeholder="Ex : remise commerciale, retour marchandise, erreur de facturation" />
          </div>

          <table class="table">
            <thead>
            <tr>
              <th></th>
              <th>Désignation</th>
              <th class="text-right">Qté max</th>
              <th class="text-right">Qté avoir</th>
              <th class="text-right">PU HT</th>
              <th class="text-right">TVA %</th>
              <th class="text-right">TTC ligne</th>
            </tr>
            </thead>
            <tbody>
              @for (l of avoirForm.lignes; track $index) {
                <tr [class.ligne--exclue]="!l.inclure">
                  <td><input type="checkbox" [(ngModel)]="l.inclure" /></td>
                  <td>{{ l.designation }}</td>
                  <td class="text-right">{{ l.quantite_max | number:'1.0-4' }}</td>
                  <td class="text-right">
                    <input type="number" class="form-control qte" [(ngModel)]="l.quantite"
                           [max]="l.quantite_max" min="0" step="any" [disabled]="!l.inclure" />
                  </td>
                  <td class="text-right">{{ l.prix_unitaire_ht | number:'1.2-2' }} €</td>
                  <td class="text-right">{{ l.taux }} %</td>
                  <td class="text-right">{{ ligneAvoirTtc(l) | number:'1.2-2' }} €</td>
                </tr>
              }
            </tbody>
          </table>

          <div class="avoir-recap">
            <span>HT : <strong>{{ avoirTotaux().ht | number:'1.2-2' }} €</strong></span>
            <span>TVA : <strong>{{ avoirTotaux().tva | number:'1.2-2' }} €</strong></span>
            <span [class.depassement]="avoirTotaux().ttc > fa.total_ttc">
              TTC : <strong>{{ avoirTotaux().ttc | number:'1.2-2' }} €</strong>
              / max {{ fa.total_ttc | number:'1.2-2' }} €
            </span>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" (click)="closeAvoirModal()">Annuler</button>
          <button class="btn btn-secondary" (click)="saveAvoir(false)" [disabled]="savingAvoir() || !avoirValide()">
            Enregistrer en brouillon
          </button>
          <button class="btn btn-primary" (click)="saveAvoir(true)" [disabled]="savingAvoir() || !avoirValide()">
            {{ savingAvoir() ? 'Enregistrement…' : 'Enregistrer et émettre' }}
          </button>
        </div>
      </div>
    }

    <!-- ── Modal de création ───────────────────────────────────── -->
    <!-- ── Mini-modal : création rapide de tiers ─────────────────── -->
    @if (showTiersForm()) {
      <div class="modal-backdrop modal-backdrop--tiers" (click)="closeTiersForm()"></div>
      <div class="modal modal--tiers">
        <div class="modal-header">
          <h2>Nouveau tiers</h2>
          <button class="modal-close" (click)="closeTiersForm()">✕</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>Raison sociale *</label>
            <input type="text" class="form-control" [(ngModel)]="tiersForm.raison_sociale"
                   (ngModelChange)="onTiersRaisonChange()"
                   placeholder="Nom de la société ou du contact" autofocus />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Code *</label>
              <input type="text" class="form-control" [(ngModel)]="tiersForm.code"
                     (ngModelChange)="tiersForm._codeTouched = true"
                     placeholder="Ex: CLI-001" style="text-transform:uppercase" />
            </div>
            <div class="form-group">
              <label>Type *</label>
              <select class="form-control" [(ngModel)]="tiersForm.type">
                <option value="CLIENT">Client</option>
                <option value="FOURNISSEUR">Fournisseur</option>
                <option value="LES_DEUX">Les deux</option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label>Email</label>
            <input type="email" class="form-control" [(ngModel)]="tiersForm.email"
                   placeholder="contact@exemple.fr" />
          </div>
          @if (tiersFormError()) {
            <div class="alert-error">{{ tiersFormError() }}</div>
          }
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" (click)="closeTiersForm()">Annuler</button>
          <button class="btn btn-primary" (click)="saveTiers()" [disabled]="savingTiers()">
            {{ savingTiers() ? 'Création…' : 'Créer le tiers' }}
          </button>
        </div>
      </div>
    }

    @if (showPaiementModal() && selectedFactureForPaiement()) {
      <div class="modal-backdrop" (click)="closePaiementModal()"></div>
      <div class="modal modal--payment">
        <div class="modal-header">
          <h2>Paiements — {{ selectedFactureForPaiement()!.numero }}</h2>
          <button class="modal-close" (click)="closePaiementModal()">✕</button>
        </div>
        <div class="modal-body">
          @if (paiementError()) {
            <div class="alert-error">{{ paiementError() }}</div>
          }
          <div class="form-row">
            <div class="form-group">
              <label>Montant</label>
              <input type="number" class="form-control" min="0" step="0.01" [(ngModel)]="paiementForm.montant" />
            </div>
            <div class="form-group">
              <label>Date paiement</label>
              <input type="datetime-local" class="form-control" [(ngModel)]="paiementForm.date_paiement" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>Mode</label>
              <select class="form-control" [(ngModel)]="paiementForm.mode">
                <option value="VIREMENT">Virement</option>
                <option value="CHEQUE">Chèque</option>
                <option value="CARTE">Carte</option>
                <option value="ESPECES">Espèces</option>
              </select>
            </div>
            <div class="form-group">
              <label>Compte bancaire</label>
              <select class="form-control" [(ngModel)]="paiementForm.compte_bancaire_id">
                @for (c of comptesBancaires(); track c.id) {
                  <option [ngValue]="c.id">{{ c.code }} — {{ c.libelle }}</option>
                }
              </select>
            </div>
            <div class="form-group">
              <label>Référence</label>
              <input class="form-control" [(ngModel)]="paiementForm.reference" />
            </div>
          </div>
          <button class="btn btn-primary btn-sm" (click)="createPaiement()" [disabled]="savingPaiement() || selectedFactureForPaiement()!.statut !== 'EMISE'">
            {{ savingPaiement() ? 'Enregistrement…' : 'Enregistrer paiement' }}
          </button>

          <h3 class="section-title">Paiements enregistrés</h3>
          @if (paiements().length === 0) {
            <p class="empty">Aucun paiement.</p>
          } @else {
            <table class="table">
              <thead>
                <tr><th>Date</th><th>Mode</th><th class="text-right">Montant</th><th>Réf.</th><th></th></tr>
              </thead>
              <tbody>
                @for (p of paiements(); track p.id) {
                  <tr>
                    <td>{{ p.date_paiement | date:'dd/MM/yyyy HH:mm' }}</td>
                    <td>{{ p.mode }}</td>
                    <td class="text-right">{{ p.montant | number:'1.2-2' }} €</td>
                    <td>{{ p.reference || '—' }}</td>
                    <td class="actions">
                      <button class="btn btn-secondary btn-sm" (click)="cancelPaiement(p)" [disabled]="savingPaiement()">Annuler</button>
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          }
        </div>
      </div>
    }

    @if (showForm()) {
      <div class="modal-backdrop" (click)="closeForm()"></div>
      <div class="modal">
        <div class="modal-header">
          <h2>Nouvelle facture</h2>
          <button class="modal-close" (click)="closeForm()">✕</button>
        </div>

        <div class="modal-body">
          <!-- Ligne 1 : Type + Tiers -->
          <div class="form-row form-row--head">
            <div class="form-group type-picker">
              <label id="facture-type-label">Type *</label>
              <div class="type-badges" role="radiogroup" aria-labelledby="facture-type-label">
                <button
                  type="button"
                  class="badge badge--vente badge--pick"
                  role="radio"
                  [attr.aria-checked]="form.type === 'VENTE'"
                  [class.badge--pick-active]="form.type === 'VENTE'"
                  (click)="setFormType('VENTE')"
                  (keydown)="onTypeSegmentKeydown($event, 'VENTE')">
                  Vente
                </button>
                <button
                  type="button"
                  class="badge badge--achat badge--pick"
                  role="radio"
                  [attr.aria-checked]="form.type === 'ACHAT'"
                  [class.badge--pick-active]="form.type === 'ACHAT'"
                  (click)="setFormType('ACHAT')"
                  (keydown)="onTypeSegmentKeydown($event, 'ACHAT')">
                  Achat
                </button>
              </div>
              <span class="type-hint">{{ form.type === 'VENTE' ? 'Facture client' : 'Facture fournisseur' }}</span>
            </div>
            <div class="form-group flex-2">
              <label class="label-with-action">
                Tiers *
                <button type="button" class="btn-add-tiers" (click)="openTiersForm()">＋ Nouveau tiers</button>
              </label>
              <app-searchable-select
                [options]="tiersOptions()"
                placeholder="— Sélectionner un tiers —"
                searchPlaceholder="Rechercher un tiers…"
                [allowClear]="false"
                [(ngModel)]="form.tiers_id">
              </app-searchable-select>
            </div>
          </div>

          <!-- Ligne 2 : Dates -->
          <div class="form-row">
            <div class="form-group">
              <label>Date de facturation *</label>
              <input type="date" class="form-control" [(ngModel)]="form.date_facture" />
            </div>
            <div class="form-group">
              <label>Date d'échéance</label>
              <input type="date" class="form-control" [(ngModel)]="form.date_echeance" />
            </div>
            <div class="form-group">
              <label>Référence externe</label>
              <input type="text" class="form-control" [(ngModel)]="form.reference_externe" placeholder="Ex: BC-2025-001" />
            </div>
          </div>

          <!-- Notes -->
          <div class="form-group">
            <label>Notes</label>
            <textarea class="form-control" [(ngModel)]="form.notes" rows="2" placeholder="Conditions de paiement, mentions légales…"></textarea>
          </div>

          <!-- ── Lignes ─────────────────────────────────────────── -->
          <div class="section-title">
            <span>Lignes de facturation</span>
            <button class="btn btn-secondary btn-sm" (click)="addLigne()">＋ Ajouter une ligne</button>
          </div>

          <div class="lignes-table-wrapper">
            <table class="lignes-table">
              <thead>
                <tr>
                  <th>Désignation</th>
                  <th class="col-num">Qté</th>
                  <th class="col-num">PU HT (€)</th>
                  <th class="col-tva">TVA</th>
                  <th class="col-num text-right">HT</th>
                  <th class="col-num text-right">TTC</th>
                  <th class="col-del"></th>
                </tr>
              </thead>
              <tbody>
                @for (ligne of form.lignes; track $index; let i = $index) {
                  <tr class="ligne-row">
                    <td>
                      <input type="text" class="form-control form-control-sm"
                             [(ngModel)]="ligne.designation"
                             (ngModelChange)="calcLigne(i)"
                             placeholder="Description du produit/service" />
                    </td>
                    <td>
                      <input type="number" class="form-control form-control-sm text-right"
                             [(ngModel)]="ligne.quantite" min="0.001" step="0.001"
                             (ngModelChange)="calcLigne(i)" />
                    </td>
                    <td>
                      <input type="number" class="form-control form-control-sm text-right"
                             [(ngModel)]="ligne.prix_unitaire_ht" min="0" step="0.01"
                             (ngModelChange)="calcLigne(i)" />
                    </td>
                    <td>
                      <app-searchable-select
                        [options]="tvaOptions()"
                        placeholder="TVA"
                        [allowClear]="false"
                        [(ngModel)]="ligne.taux_tva_id"
                        (valueChange)="calcLigne(i)">
                      </app-searchable-select>
                    </td>
                    <td class="text-right computed">{{ ligne.montant_ht | number:'1.2-2' }} €</td>
                    <td class="text-right computed"><strong>{{ ligne.montant_ttc | number:'1.2-2' }} €</strong></td>
                    <td>
                      @if (form.lignes.length > 1) {
                        <button class="btn-del" (click)="removeLigne(i)" title="Supprimer">✕</button>
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>

          <!-- ── Totaux ─────────────────────────────────────────── -->
          <div class="totaux">
            <div class="total-row"><span>Total HT</span><span>{{ totalHT() | number:'1.2-2' }} €</span></div>
            <div class="total-row"><span>Total TVA</span><span>{{ totalTVA() | number:'1.2-2' }} €</span></div>
            <div class="total-row total-ttc"><span>Total TTC</span><span>{{ totalTTC() | number:'1.2-2' }} €</span></div>
          </div>

          @if (formError()) {
            <div class="alert-error">{{ formError() }}</div>
          }
        </div>

        <div class="modal-footer">
          <button class="btn btn-secondary" (click)="closeForm()">Annuler</button>
          <button class="btn btn-primary" (click)="save()" [disabled]="saving()">
            {{ saving() ? 'Enregistrement…' : 'Enregistrer en brouillon' }}
          </button>
        </div>
      </div>
    }
  `,
  styles: [`
    /* ── Layout ──────────────────────────────────────────────────── */
    .page-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: 1.5rem; }
    .header-actions { display: flex; gap: 0.5rem; align-items: center; }
    .badge--retard { background: #fee2e2; color: #991b1b; margin-left: 0.3rem; }
    .modal--avoir { max-width: 760px; width: 100%; }
    .modal--avoir .qte { width: 90px; text-align: right; padding: 0.3rem 0.45rem; }
    .ligne--exclue td { opacity: 0.45; }
    .avoir-recap { display: flex; gap: 1.5rem; justify-content: flex-end; margin-top: 0.75rem; font-size: 0.9rem; flex-wrap: wrap; }
    .avoir-recap .depassement { color: #dc2626; }
    .page-header h1 { margin: 0; font-size: 1.5rem; font-weight: 700; }
    .subtitle { margin: 0.25rem 0 0; font-size: 0.85rem; color: #6b7280; }

    .filters-bar { display: flex; gap: 1rem; margin-bottom: 1rem; flex-wrap: wrap; align-items: flex-start; }
    .filter-badges { display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }
    .badge--filter {
      cursor: pointer;
      border: 2px solid transparent;
      font-family: inherit;
      transition: box-shadow 0.12s, border-color 0.12s, opacity 0.12s;
    }
    .badge--filter:not(.badge--vente):not(.badge--achat) {
      background: #f3f4f6;
      color: #374151;
    }
    .badge--filter:not(.badge--filter-active) { opacity: 0.72; }
    .badge--filter.badge--filter-active { opacity: 1; font-weight: 600; box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.2); }
    .badge--filter.badge--vente:not(.badge--filter-active) { background: transparent; border-color: #93c5fd; }
    .badge--filter.badge--achat:not(.badge--filter-active) { background: transparent; border-color: #fcd34d; }
    .badge--filter.badge--brouillon:not(.badge--filter-active) { background: transparent; border-color: #d1d5db; }
    .badge--filter.badge--emise:not(.badge--filter-active) { background: transparent; border-color: #93c5fd; }
    .badge--filter.badge--payee:not(.badge--filter-active) { background: transparent; border-color: #6ee7b7; }
    .badge--filter.badge--annulee:not(.badge--filter-active) { background: transparent; border-color: #fca5a5; }
    .badge--filter:hover { opacity: 1; }
    .form-control { padding: 0.5rem 0.75rem; border: 1px solid #d1d5db; border-radius: 6px; font-size: 0.875rem; width: 100%; box-sizing: border-box; }
    .form-control:focus { outline: none; border-color: #6366f1; box-shadow: 0 0 0 3px rgba(99,102,241,.15); }
    textarea.form-control { resize: vertical; }

    /* ── Card / Table ─────────────────────────────────────────────── */
    .card { background: var(--bg-card, white); border-radius: 8px; padding: 1.5rem; box-shadow: 0 1px 3px rgba(0,0,0,.1); min-width: 0; }
    .table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    .table th, .table td { padding: 0.75rem; text-align: left; border-bottom: 1px solid #f3f4f6; }
    .table th { font-weight: 600; color: #6b7280; font-size: 0.75rem; text-transform: uppercase; }
    .table tbody tr:hover { background: #f9fafb; }
    .text-right { text-align: right !important; }
    .mono { font-family: monospace; font-size: 0.8rem; }

    .empty-state { text-align: center; padding: 3rem 1rem; color: #6b7280; }
    .empty-icon { font-size: 3rem; margin-bottom: 1rem; }

    /* ── Badges ───────────────────────────────────────────────────── */
    .badge { padding: 0.25rem 0.6rem; border-radius: 4px; font-size: 0.75rem; font-weight: 500; }
    .badge--vente { background: #dbeafe; color: #1e40af; }
    .badge--achat { background: #fef3c7; color: #92400e; }

    .type-picker { flex: 0 0 auto; min-width: 11rem; }
    .type-badges { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    .badge--pick {
      cursor: pointer;
      border: 2px solid transparent;
      font-family: inherit;
      font-size: 0.85rem;
      padding: 0.45rem 1rem;
      border-radius: 999px;
      transition: opacity 0.12s, box-shadow 0.12s, border-color 0.12s;
    }
    .badge--pick:not(.badge--pick-active) { opacity: 0.65; background: transparent; }
    .badge--pick.badge--vente:not(.badge--pick-active) { border-color: #93c5fd; color: #1e40af; }
    .badge--pick.badge--achat:not(.badge--pick-active) { border-color: #fcd34d; color: #92400e; }
    .badge--pick.badge--pick-active { opacity: 1; font-weight: 600; box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.18); }
    .badge--pick:hover { opacity: 1; }
    .badge--pick:focus-visible { outline: 2px solid #6366f1; outline-offset: 2px; }
    .type-hint { font-size: 0.75rem; color: #6b7280; margin-top: 0.15rem; }

    .badge--brouillon { background: #f3f4f6; color: #6b7280; }
    .badge--emise { background: #dbeafe; color: #1e40af; }
    .badge--payee { background: #d1fae5; color: #065f46; }
    .badge--annulee { background: #fee2e2; color: #991b1b; }

    /* ── Pagination / Actions ─────────────────────────────────────── */
    .pagination { display: flex; align-items: center; gap: 1rem; justify-content: center; padding-top: 1rem; }
    .actions { white-space: nowrap; display: flex; gap: 0.35rem; flex-wrap: wrap; }
    .btn { padding: 0.5rem 1rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.875rem; font-weight: 500; transition: opacity .15s; display: inline-flex; align-items: center; gap: .4rem; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .btn-primary { background: #6366f1; color: white; }
    .btn-primary:hover:not(:disabled) { background: #4f46e5; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn-secondary:hover:not(:disabled) { background: #e5e7eb; }
    .btn-success { background: #22c55e; color: white; }
    .btn-sm { padding: 0.3rem 0.65rem; font-size: 0.78rem; }
    .btn-icon { font-weight: 700; }

    /* ── Modal ────────────────────────────────────────────────────── */
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; animation: fadeIn .15s; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
             background: var(--bg-card, white); border-radius: 12px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
             width: min(860px, 96vw); max-height: 92vh; display: flex; flex-direction: column;
             z-index: 101; animation: slideIn .2s; }
    .modal--payment { width: min(920px, 96vw); }
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes slideIn { from { transform: translate(-50%,-48%); opacity: 0; } to { transform: translate(-50%,-50%); opacity: 1; } }
    @keyframes slideInMobile { from { transform: translateY(10px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }

    .modal-header { display: flex; justify-content: space-between; align-items: center;
                    padding: 1.25rem 1.5rem; border-bottom: 1px solid #f3f4f6; }
    .modal-header h2 { margin: 0; font-size: 1.15rem; font-weight: 700; }
    .modal-close { background: none; border: none; font-size: 1.2rem; cursor: pointer; color: #9ca3af; padding: 0.25rem; border-radius: 4px; }
    .modal-close:hover { color: #374151; background: #f3f4f6; }

    .modal-body { padding: 1.5rem; overflow-y: auto; flex: 1; }
    .modal-footer { padding: 1rem 1.5rem; border-top: 1px solid #f3f4f6; display: flex; justify-content: flex-end; gap: 0.75rem; }

    /* ── Form ─────────────────────────────────────────────────────── */
    .form-row { display: flex; gap: 1rem; margin-bottom: 1rem; }
    .form-group { display: flex; flex-direction: column; gap: 0.4rem; flex: 1; }
    .form-group label { font-size: 0.8rem; font-weight: 600; color: #374151; }
    .flex-2 { flex: 2; }

    /* ── Lignes table ─────────────────────────────────────────────── */
    .section-title { display: flex; justify-content: space-between; align-items: center;
                     font-size: 0.85rem; font-weight: 700; color: #374151;
                     margin: 1.5rem 0 0.75rem; padding-bottom: 0.5rem; border-bottom: 2px solid #6366f1; }
    .lignes-table-wrapper { overflow: visible; }
    .lignes-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
    .lignes-table th { background: #f9fafb; padding: 0.5rem 0.6rem; font-size: 0.72rem; font-weight: 600;
                       text-transform: uppercase; color: #6b7280; border-bottom: 1px solid #e5e7eb; text-align: left; }
    .lignes-table td { padding: 0.4rem 0.4rem; border-bottom: 1px solid #f3f4f6; vertical-align: middle; }
    .ligne-row:last-child td { border-bottom: none; }
    .col-num { width: 100px; }
    .col-tva { width: 140px; }
    .col-del { width: 36px; }
    .form-control-sm { padding: 0.35rem 0.5rem; font-size: 0.82rem; }
    .computed { color: #374151; font-size: 0.82rem; white-space: nowrap; padding: 0 0.5rem; }
    .btn-del { background: none; border: none; color: #ef4444; cursor: pointer; font-size: 0.9rem;
               width: 28px; height: 28px; border-radius: 4px; display: flex; align-items: center; justify-content: center; }
    .btn-del:hover { background: #fee2e2; }

    /* ── Totaux ───────────────────────────────────────────────────── */
    .totaux { display: flex; flex-direction: column; align-items: flex-end; gap: 0.3rem;
              margin-top: 1rem; padding: 1rem; background: #f9fafb; border-radius: 8px; }
    .total-row { display: flex; gap: 3rem; font-size: 0.875rem; color: #374151; }
    .total-row span:last-child { min-width: 120px; text-align: right; }
    .total-ttc { font-size: 1rem; font-weight: 700; color: #111827; padding-top: 0.5rem;
                 border-top: 1px solid #d1d5db; margin-top: 0.25rem; }

    .alert-error { margin-top: 1rem; padding: 0.75rem 1rem; background: #fee2e2;
                   border-left: 4px solid #ef4444; border-radius: 4px; font-size: 0.875rem; color: #991b1b; }
    .page-alert { margin-bottom: 1rem; margin-top: 0; }

    @media (max-width: 760px) {
      .page-header {
        align-items: stretch;
        flex-direction: column;
      }

      .page-header .btn {
        width: 100%;
      }

      .card {
        padding: 1rem;
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
      }

      .table {
        min-width: 860px;
      }

      .pagination,
      .modal-footer,
      .section-title {
        align-items: stretch;
        flex-direction: column;
      }

      .pagination .btn,
      .modal-footer .btn,
      .section-title .btn {
        justify-content: center;
        width: 100%;
      }

      .modal {
        top: 8px;
        left: 8px;
        right: 8px;
        bottom: 8px;
        width: auto;
        max-height: none;
        transform: none;
        animation: slideInMobile .2s;
      }

      .modal-header,
      .modal-body,
      .modal-footer {
        padding-inline: 1rem;
      }

      .form-row {
        flex-direction: column;
        gap: 0.75rem;
      }

      .lignes-table {
        min-width: 760px;
      }

      .totaux {
        align-items: stretch;
      }

      .total-row {
        gap: 1rem;
        justify-content: space-between;
      }
    }

    /* ── Bouton création rapide tiers ────────────────────────────── */
    .label-with-action { display: flex; justify-content: space-between; align-items: center; }
    .btn-add-tiers { background: none; border: 1px dashed #6366f1; color: #6366f1; border-radius: 4px;
                     font-size: 0.72rem; font-weight: 600; padding: 0.15rem 0.5rem; cursor: pointer;
                     white-space: nowrap; transition: background .15s, color .15s; line-height: 1.4; }
    .btn-add-tiers:hover { background: #eef2ff; }

    /* ── Mini-modal tiers ────────────────────────────────────────── */
    .modal-backdrop--tiers { z-index: 102; background: rgba(0,0,0,.25); }
    .modal--tiers { z-index: 103; width: min(460px, 96vw); max-height: 80vh; }
  `],
})
export class FacturesPage implements OnInit {
  private rapportsApi = inject(RapportsApiService);
  private facturationApi = inject(FacturationApiService);
  private tresorerieApi = inject(TresorerieApiService);
  private comptaApi = inject(ComptaApiService);

  // ── Liste ──────────────────────────────────────────────────────
  factures = signal<Facture[]>([]);
  total    = signal(0);
  skip     = signal(0);
  typeFilter   = signal('');
  statutFilter = signal('');
  pageMessage = signal('');

  readonly exportFormats: ExportFormat[] = ['xlsx', 'csv'];
  exportFacturesFn = (format: ExportFormat) =>
    this.rapportsApi.exportFactures({
      type: this.typeFilter() || undefined,
      statut: this.statutFilter() || undefined,
      format,
    });

  enRetard(f: Facture): boolean {
    return f.statut === 'EMISE' && !!f.date_echeance && new Date(f.date_echeance) < new Date();
  }

  // ── Avoirs ─────────────────────────────────────────────────────
  showAvoirModal = signal(false);
  avoirFacture = signal<Facture | null>(null);
  savingAvoir = signal(false);
  avoirError = signal('');
  avoirForm: {
    date_avoir: string;
    motif: string;
    lignes: {
      inclure: boolean;
      designation: string;
      quantite: number;
      quantite_max: number;
      prix_unitaire_ht: number;
      taux: number;
      taux_tva_id: number | null;
    }[];
  } = { date_avoir: '', motif: '', lignes: [] };

  openAvoirModal(facture: Facture): void {
    this.avoirFacture.set(facture);
    this.avoirError.set('');
    this.avoirForm = {
      date_avoir: new Date().toISOString().slice(0, 10),
      motif: '',
      lignes: facture.lignes.map((l) => ({
        inclure: true,
        designation: l.designation,
        quantite: Number(l.quantite),
        quantite_max: Number(l.quantite),
        prix_unitaire_ht: Number(l.prix_unitaire_ht),
        taux: Number(l.taux_tva?.taux ?? 0),
        taux_tva_id: l.taux_tva_id ?? null,
      })),
    };
    this.showAvoirModal.set(true);
  }

  closeAvoirModal(): void {
    this.showAvoirModal.set(false);
    this.avoirFacture.set(null);
  }

  private ligneAvoirHt(l: { quantite: number; prix_unitaire_ht: number }): number {
    return Math.round(Number(l.quantite) * Number(l.prix_unitaire_ht) * 100) / 100;
  }

  private ligneAvoirTva(l: { quantite: number; prix_unitaire_ht: number; taux: number }): number {
    return Math.round(this.ligneAvoirHt(l) * Number(l.taux)) / 100;
  }

  ligneAvoirTtc(l: { inclure: boolean; quantite: number; prix_unitaire_ht: number; taux: number }): number {
    if (!l.inclure) return 0;
    return this.ligneAvoirHt(l) + this.ligneAvoirTva(l);
  }

  avoirTotaux(): { ht: number; tva: number; ttc: number } {
    let ht = 0, tva = 0;
    for (const l of this.avoirForm.lignes) {
      if (!l.inclure) continue;
      ht += this.ligneAvoirHt(l);
      tva += this.ligneAvoirTva(l);
    }
    ht = Math.round(ht * 100) / 100;
    tva = Math.round(tva * 100) / 100;
    return { ht, tva, ttc: Math.round((ht + tva) * 100) / 100 };
  }

  avoirValide(): boolean {
    const facture = this.avoirFacture();
    if (!facture || !this.avoirForm.motif.trim() || !this.avoirForm.date_avoir) return false;
    const lignes = this.avoirForm.lignes.filter((l) => l.inclure && l.quantite > 0);
    if (lignes.length === 0) return false;
    if (lignes.some((l) => l.quantite > l.quantite_max)) return false;
    return this.avoirTotaux().ttc <= Number(facture.total_ttc);
  }

  saveAvoir(emettre: boolean): void {
    const facture = this.avoirFacture();
    if (!facture || !this.avoirValide()) return;
    this.savingAvoir.set(true);
    this.avoirError.set('');

    const payload = {
      facture_origine_id: facture.id,
      date_avoir: new Date(this.avoirForm.date_avoir).toISOString(),
      motif: this.avoirForm.motif.trim(),
      lignes: this.avoirForm.lignes
        .filter((l) => l.inclure && l.quantite > 0)
        .map((l) => ({
          designation: l.designation,
          quantite: l.quantite,
          prix_unitaire_ht: l.prix_unitaire_ht,
          montant_ht: this.ligneAvoirHt(l),
          montant_tva: this.ligneAvoirTva(l),
          montant_ttc: this.ligneAvoirHt(l) + this.ligneAvoirTva(l),
          taux_tva_id: l.taux_tva_id,
        })),
    };

    this.facturationApi.createAvoir(payload).subscribe({
      next: (avoir) => {
        if (!emettre) {
          this.savingAvoir.set(false);
          this.closeAvoirModal();
          this.pageMessage.set(`Avoir ${avoir.numero_avoir} enregistré en brouillon.`);
          return;
        }
        this.facturationApi.emettreAvoir(avoir.id).subscribe({
          next: (emis) => {
            this.savingAvoir.set(false);
            this.closeAvoirModal();
            this.pageMessage.set(`Avoir ${emis.numero_avoir} émis.`);
          },
          error: (err: any) => {
            this.savingAvoir.set(false);
            this.avoirError.set(getApiErrorMessage(err, "L'avoir a été créé en brouillon mais l'émission a échoué."));
          },
        });
      },
      error: (err: any) => {
        this.savingAvoir.set(false);
        this.avoirError.set(getApiErrorMessage(err, "Création de l'avoir impossible."));
      },
    });
  }
  pdfLoadingId = signal<number | null>(null);
  showPaiementModal = signal(false);
  selectedFactureForPaiement = signal<Facture | null>(null);
  paiements = signal<Paiement[]>([]);
  comptesBancaires = signal<CompteBancaire[]>([]);
  savingPaiement = signal(false);
  paiementError = signal('');
  paiementForm: { montant: number; date_paiement: string; mode: string; compte_bancaire_id: number; reference: string } = {
    montant: 0,
    date_paiement: '',
    mode: 'VIREMENT',
    compte_bancaire_id: 0,
    reference: '',
  };
  readonly limit = 20;

  // ── Données référentielles ────────────────────────────────────
  tiers   = signal<Tiers[]>([]);
  tauxTVA = signal<TauxTVA[]>([]);

  // ── Formulaire ────────────────────────────────────────────────
  showForm  = signal(false);
  saving    = signal(false);
  formError = signal('');

  // ── Mini-formulaire tiers ──────────────────────────────────────
  showTiersForm  = signal(false);
  savingTiers    = signal(false);
  tiersFormError = signal('');
  tiersForm: { code: string; raison_sociale: string; type: string; email: string; _codeTouched: boolean } = this.emptyTiersForm();

  form: {
    type: string;
    tiers_id: number | '';
    date_facture: string;
    date_echeance: string;
    reference_externe: string;
    notes: string;
    lignes: LigneForm[];
  } = this.emptyForm();

  // Totaux calculés
  totalHT  = computed(() => this.form.lignes.reduce((s, l) => s + (l.montant_ht  ?? 0), 0));
  totalTVA = computed(() => this.form.lignes.reduce((s, l) => s + (l.montant_tva ?? 0), 0));
  totalTTC = computed(() => this.form.lignes.reduce((s, l) => s + (l.montant_ttc ?? 0), 0));

  // Options pour SearchableSelect
  tiersOptions = computed(() =>
    this.tiers().map(t => ({
      value: t.id,
      label: t.raison_sociale,
      sub: t.type + (t.siret ? ` · ${t.siret}` : ''),
    }))
  );

  tvaOptions = computed(() =>
    this.tauxTVA().map(t => ({
      value: t.id,
      label: `${t.libelle}`,
      sub: `${t.taux} %`,
    }))
  );

  // ── Lifecycle ─────────────────────────────────────────────────
  ngOnInit(): void { this.load(); }

  load(): void {
    this.facturationApi.getFactures(this.skip(), this.limit, this.typeFilter() || undefined, this.statutFilter() || undefined)
      .subscribe(r => { this.factures.set(r.data); this.total.set(r.meta.total); });
  }

  // ── Filtres / Pagination ──────────────────────────────────────
  setTypeFilter(value: string): void {
    this.typeFilter.set(value);
    this.skip.set(0);
    this.load();
  }
  setStatutFilter(value: string): void {
    this.statutFilter.set(value);
    this.skip.set(0);
    this.load();
  }
  prevPage(): void { this.skip.update(s => Math.max(0, s - this.limit)); this.load(); }
  nextPage(): void { this.skip.update(s => s + this.limit); this.load(); }

  // ── Action Émettre ─────────────────────────────────────────────
  emettre(f: Facture): void {
    this.facturationApi.emettreFacture(f.id).subscribe(() => this.load());
  }

  canDownloadPdf(f: Facture): boolean {
    return f.statut === 'EMISE' || f.statut === 'PAYEE';
  }

  openPaiementModal(f: Facture): void {
    this.selectedFactureForPaiement.set(f);
    this.showPaiementModal.set(true);
    this.paiementError.set('');
    this.paiementForm = {
      montant: Number(f.total_ttc),
      date_paiement: new Date().toISOString().slice(0, 16),
      mode: 'VIREMENT',
      compte_bancaire_id: this.comptesBancaires()[0]?.id ?? 0,
      reference: '',
    };
    if (this.comptesBancaires().length === 0) {
      this.tresorerieApi.getComptesBancaires().subscribe({
        next: (list) => {
          this.comptesBancaires.set(list);
          if (list.length && !this.paiementForm.compte_bancaire_id) this.paiementForm.compte_bancaire_id = list[0].id;
        },
      });
    }
    this.loadPaiements();
  }

  closePaiementModal(): void {
    this.showPaiementModal.set(false);
    this.selectedFactureForPaiement.set(null);
    this.paiements.set([]);
  }

  loadPaiements(): void {
    const facture = this.selectedFactureForPaiement();
    if (!facture) return;
    this.facturationApi.listPaiements(facture.id).subscribe({
      next: (list) => this.paiements.set(list),
      error: (err: any) => this.paiementError.set(getApiErrorMessage(err, 'Impossible de charger les paiements.')),
    });
  }

  createPaiement(): void {
    const facture = this.selectedFactureForPaiement();
    if (!facture || !this.paiementForm.compte_bancaire_id) return;
    if (!this.paiementForm.date_paiement) {
      this.paiementError.set('La date de paiement est requise.');
      return;
    }
    this.savingPaiement.set(true);
    this.paiementError.set('');
    const parsedDate = new Date(this.paiementForm.date_paiement);
    if (Number.isNaN(parsedDate.getTime())) {
      this.paiementError.set('Date de paiement invalide.');
      this.savingPaiement.set(false);
      return;
    }
    const dateIso = parsedDate.toISOString();
    this.facturationApi.createPaiement(facture.id, {
      montant: Number(this.paiementForm.montant),
      date_paiement: dateIso,
      mode: this.paiementForm.mode,
      compte_bancaire_id: Number(this.paiementForm.compte_bancaire_id),
      reference: this.paiementForm.reference || undefined,
    }).subscribe({
      next: () => {
        this.savingPaiement.set(false);
        this.loadPaiements();
        this.load();
      },
      error: (err: any) => {
        this.paiementError.set(getApiErrorMessage(err, 'Paiement impossible.'));
        this.savingPaiement.set(false);
      },
    });
  }

  cancelPaiement(p: Paiement): void {
    if (!confirm('Annuler ce paiement ?')) return;
    this.savingPaiement.set(true);
    this.facturationApi.cancelPaiement(p.id).subscribe({
      next: () => {
        this.savingPaiement.set(false);
        this.loadPaiements();
        this.load();
      },
      error: (err: any) => {
        this.paiementError.set(getApiErrorMessage(err, 'Annulation impossible.'));
        this.savingPaiement.set(false);
      },
    });
  }

  downloadPdf(f: Facture): void {
    this.pageMessage.set('');
    this.pdfLoadingId.set(f.id);
    this.facturationApi.downloadFacturePdf(f.id).subscribe({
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
            try {
              const body = JSON.parse(text);
              this.pageMessage.set(body.message ?? 'Impossible de télécharger le PDF.');
            } catch {
              this.pageMessage.set('Impossible de télécharger le PDF.');
            }
          });
        } else {
          this.pageMessage.set(getApiErrorMessage(err, 'Impossible de télécharger le PDF.'));
        }
      },
    });
  }

  // ── Formulaire de création ─────────────────────────────────────
  openForm(): void {
    this.form = this.emptyForm();
    this.formError.set('');

    // Charger tiers & TVA si pas encore fait
    if (this.tiers().length === 0) {
      this.facturationApi.getTiers(0, 200).subscribe(r => this.tiers.set(r.data));
    }
    if (this.tauxTVA().length === 0) {
      this.comptaApi.getTauxTVA().subscribe(list => {
        this.tauxTVA.set(list);
        // Pré-sélectionner le premier taux sur chaque ligne existante
        if (list.length > 0) {
          this.form.lignes.forEach(l => { if (!l.taux_tva_id) l.taux_tva_id = list[0].id; });
        }
      });
    } else if (this.tauxTVA().length > 0) {
      this.form.lignes.forEach(l => { if (!l.taux_tva_id) l.taux_tva_id = this.tauxTVA()[0].id; });
    }

    this.showForm.set(true);
  }

  closeForm(): void { this.showForm.set(false); }

  setFormType(type: 'VENTE' | 'ACHAT'): void {
    this.form.type = type;
  }

  onTypeSegmentKeydown(event: KeyboardEvent, current: 'VENTE' | 'ACHAT'): void {
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      event.preventDefault();
      this.form.type = current === 'VENTE' ? 'ACHAT' : 'VENTE';
    } else if (event.key === ' ' || event.key === 'Enter') {
      event.preventDefault();
      this.setFormType(current);
    }
  }

  addLigne(): void {
    this.form.lignes.push({
      designation: '', quantite: 1, prix_unitaire_ht: 0,
      taux_tva_id: this.tauxTVA()[0]?.id ?? 0,
      montant_ht: 0, montant_tva: 0, montant_ttc: 0,
    });
  }

  removeLigne(i: number): void { this.form.lignes.splice(i, 1); }

  calcLigne(i: number): void {
    const ligne = this.form.lignes[i];
    const tva = this.tauxTVA().find(t => t.id === +ligne.taux_tva_id);
    const ht  = Math.round((ligne.quantite ?? 0) * (ligne.prix_unitaire_ht ?? 0) * 100) / 100;
    const tvaMontant = tva ? Math.round(ht * tva.taux) / 100 : 0;
    ligne.montant_ht  = ht;
    ligne.montant_tva = tvaMontant;
    ligne.montant_ttc = Math.round((ht + tvaMontant) * 100) / 100;
  }

  save(): void {
    // Validation
    if (!this.form.tiers_id) { this.formError.set('Veuillez sélectionner un tiers.'); return; }
    if (!this.form.date_facture) { this.formError.set('La date de facturation est requise.'); return; }
    if (this.form.lignes.some(l => !l.designation.trim())) { this.formError.set('Chaque ligne doit avoir une désignation.'); return; }
    if (this.form.lignes.some(l => l.quantite <= 0)) { this.formError.set('La quantité doit être supérieure à 0.'); return; }

    this.formError.set('');
    this.saving.set(true);

    const payload = {
      tiers_id: +this.form.tiers_id,
      type: this.form.type,
      date_facture: this.form.date_facture,
      date_echeance: this.form.date_echeance || undefined,
      reference_externe: this.form.reference_externe || undefined,
      notes: this.form.notes || undefined,
      lignes: this.form.lignes.map(l => ({
        designation: l.designation,
        quantite: l.quantite,
        prix_unitaire_ht: l.prix_unitaire_ht,
        taux_tva_id: +l.taux_tva_id,
      })),
    };

    this.facturationApi.createFacture(payload).subscribe({
      next: () => {
        this.saving.set(false);
        this.closeForm();
        this.load();
      },
      error: (err: any) => {
        this.saving.set(false);
        this.formError.set(err?.error?.message ?? 'Erreur lors de la création de la facture.');
      },
    });
  }

  // ── Helpers ────────────────────────────────────────────────────
  statutBadge(statut: string): string {
    const map: Record<string, string> = {
      BROUILLON: 'badge--brouillon', EMISE: 'badge--emise',
      PAYEE: 'badge--payee', ANNULEE: 'badge--annulee',
    };
    return map[statut] ?? '';
  }

  // ── Tiers rapide ───────────────────────────────────────────────
  openTiersForm(): void {
    this.tiersForm = this.emptyTiersForm();
    this.tiersFormError.set('');
    this.showTiersForm.set(true);
  }

  closeTiersForm(): void { this.showTiersForm.set(false); }

  onTiersRaisonChange(): void {
    if (!this.tiersForm._codeTouched && this.tiersForm.raison_sociale) {
      this.tiersForm.code = this.tiersForm.raison_sociale
        .normalize('NFD').replace(/[̀-ͯ]/g, '')
        .toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 6);
    }
  }

  saveTiers(): void {
    if (!this.tiersForm.code.trim())         { this.tiersFormError.set('Le code est requis.'); return; }
    if (!this.tiersForm.raison_sociale.trim()) { this.tiersFormError.set('La raison sociale est requise.'); return; }

    this.savingTiers.set(true);
    const payload: TiersCreateRequest = {
      code: this.tiersForm.code.trim().toUpperCase(),
      raison_sociale: this.tiersForm.raison_sociale.trim(),
      type: this.tiersForm.type as TiersCreateRequest['type'],
      email: this.tiersForm.email || undefined,
    };

    this.facturationApi.createTiers(payload).subscribe({
      next: (created: any) => {
        this.savingTiers.set(false);
        this.tiers.update(list => [...list, created]);
        this.form.tiers_id = created.id;
        this.closeTiersForm();
      },
      error: (err: any) => {
        this.savingTiers.set(false);
        this.tiersFormError.set(err?.error?.message ?? 'Erreur lors de la création du tiers.');
      },
    });
  }

  private emptyTiersForm() {
    return { code: '', raison_sociale: '', type: 'CLIENT', email: '', _codeTouched: false };
  }

  private emptyForm() {
    return {
      type: 'VENTE',
      tiers_id: '' as number | '',
      date_facture: new Date().toISOString().slice(0, 10),
      date_echeance: '',
      reference_externe: '',
      notes: '',
      lignes: [{ designation: '', quantite: 1, prix_unitaire_ht: 0, taux_tva_id: 0, montant_ht: 0, montant_tva: 0, montant_ttc: 0 }],
    };
  }
}
