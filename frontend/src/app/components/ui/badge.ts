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
      border-radius: 6px;
      font-size: 11.5px;
      font-weight: 600;
      line-height: 1;
    }
    .badge--admin { background: #F2E8D0; color: #7A5A2A; border: 1px solid #D4B876; }
    .badge--manager { background: #d1fae5; color: #065f46; border: 1px solid #a7f3d0; }
    .badge--comptable { background: #F2E8D0; color: #7A5A2A; border: 1px solid #D4B876; }
    .badge--success { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
    .badge--danger { background: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
    .badge--warning { background: #F2E8D0; color: #7A5A2A; border: 1px solid #D4B876; }
    .badge--neutral { background: #f1f5f9; color: #475569; border: 1px solid #e2e8f0; }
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
