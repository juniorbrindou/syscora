import { Component, Input, computed } from '@angular/core';
import { NgClass } from '@angular/common';

@Component({
  selector: 'app-ui-badge',
  standalone: true,
  imports: [NgClass],
  template: `
    <span class="badge" [ngClass]="badgeClass()">
      {{ displayLabel() }}
    </span>
  `,
  styles: [`
    .badge {
      display: inline-flex;
      align-items: center;
      padding: 4px 10px;
      border-radius: 4px;
      font-size: 11.5px;
      font-weight: 600;
      line-height: 1;
    }
    .badge--admin { background: var(--primary-bg); color: var(--primary-dark); border: 1px solid var(--primary); }
    .badge--manager { background: var(--success-bg); color: var(--success); border: 1px solid var(--success-bg); }
    .badge--comptable { background: var(--primary-bg); color: var(--primary-dark); border: 1px solid var(--primary); }
    .badge--success { background: #ecfdf5; color: #047857; border: 1px solid var(--success-bg); }
    .badge--danger { background: var(--danger-bg); color: var(--danger); border: 1px solid #fecaca; }
    .badge--warning { background: var(--primary-bg); color: var(--primary-dark); border: 1px solid var(--primary); }
    .badge--neutral { background: var(--border-light); color: var(--text-secondary); border: 1px solid var(--border-light); }
  `]
})
export class UiBadgeComponent {
  @Input({ required: true }) type!: string;
  @Input() label?: string;

  badgeClass = computed(() => {
    const t = this.type.toUpperCase();
    if (t === 'ADMIN') return 'badge--admin';
    if (t === 'MANAGER') return 'badge--manager';
    if (t === 'COMPTABLE') return 'badge--comptable';
    if (t === 'CHARGE' || t === 'DEBIT') return 'badge--danger';
    if (t === 'PRODUIT' || t === 'CREDIT' || t === 'ACTIVE' || t === 'ACTIF') return 'badge--success';
    if (t === 'NEUTRE' || t === 'INACTIVE' || t === 'INACTIF') return 'badge--neutral';
    return 'badge--neutral';
  });

  displayLabel = computed(() => {
    if (this.label) return this.label;
    const t = this.type.toUpperCase();
    if (t === 'ADMIN') return 'Administrateur';
    if (t === 'MANAGER') return 'Manager';
    if (t === 'COMPTABLE') return 'Comptable';
    if (t === 'CHARGE') return 'Charge';
    if (t === 'PRODUIT') return 'Produit';
    if (t === 'NEUTRE') return 'Neutre';
    if (t === 'DEBIT') return 'Débit';
    if (t === 'CREDIT') return 'Crédit';
    if (t === 'ACTIF' || t === 'ACTIVE') return 'Actif';
    if (t === 'INACTIF' || t === 'INACTIVE') return 'Inactif';
    return this.type;
  });
}
