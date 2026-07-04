import { Component, Input, computed } from '@angular/core';
import { NgClass } from '@angular/common';

@Component({
  selector: 'app-kpi-card',
  standalone: true,
  imports: [NgClass],
  template: `
    <div class="kpi-card" [ngClass]="themeClass()">
      <div class="kpi-icon" [ngClass]="iconClass()">
        <ng-content select="[kpi-icon]"></ng-content>
      </div>
      <div class="kpi-body">
        <span class="kpi-label">{{ label }}</span>
        <span class="kpi-value" [ngClass]="valueClass()">{{ value }}</span>
        @if (helpText) {
          <span class="kpi-help">{{ helpText }}</span>
        }
      </div>
    </div>
  `,
  styles: [`
    :host { display: block; }

    .kpi-card {
      background: var(--bg-card, #FDFAF5);
      border: 1px solid var(--border-color, #D4C9BC);
      border-radius: 5px;
      padding: 18px 20px 16px;
      display: flex;
      align-items: flex-start;
      gap: 14px;
      width: 100%;
      position: relative;
      overflow: hidden;
      transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    .kpi-card:hover {
      transform: translateY(-2px);
      box-shadow: 0 6px 20px rgba(26,23,20,0.07);
    }

    /* Thin top accent line */
    .kpi-card::before {
      content: '';
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 2px;
      opacity: 0.7;
    }

    .kpi-card--charges::before  { background: var(--danger, #7C2020); }
    .kpi-card--produits::before { background: var(--success, #166534); }
    .kpi-card--success::before  { background: var(--success, #166534); }
    .kpi-card--danger::before   { background: var(--danger, #7C2020); }
    .kpi-card--primary::before  { background: var(--gold, #A67C3C); }
    .kpi-card--neutral::before  { background: var(--text-tertiary, #A89D93); }

    .kpi-icon {
      width: 36px;
      height: 36px;
      border-radius: 4px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      margin-top: 3px;
    }

    .kpi-icon--charges  { background: var(--danger-bg, #FEE2E2);  color: var(--danger, #7C2020); }
    .kpi-icon--produits { background: var(--success-bg, #DCFCE7); color: var(--success, #166534); }
    .kpi-icon--success  { background: var(--success-bg, #DCFCE7); color: var(--success, #166534); }
    .kpi-icon--danger   { background: var(--danger-bg, #FEE2E2);  color: var(--danger, #7C2020); }
    .kpi-icon--neutral  { background: var(--neutral-bg, #EBE4D8); color: var(--text-secondary, #786E64); }
    .kpi-icon--primary  { background: var(--gold-light, #F2E8D0); color: var(--gold-dark, #7A5A2A); }

    .kpi-body {
      display: flex;
      flex-direction: column;
      min-width: 0;
      flex: 1;
      gap: 2px;
    }

    .kpi-label {
      font-size: 10.5px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--text-tertiary, #A89D93);
      overflow-wrap: anywhere;
    }

    .kpi-value {
      font-family: var(--font-ui, 'DM Sans', system-ui, sans-serif);
      font-variant-numeric: tabular-nums;
      font-size: 20px;
      font-weight: 500;
      color: var(--text-primary, #1A1714);
      letter-spacing: -0.02em;
      line-height: 1.1;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 100%;
    }

    .kpi-value--success { color: var(--success, #166534); }
    .kpi-value--danger  { color: var(--danger, #7C2020); }

    .kpi-help {
      font-size: 11px;
      color: var(--text-tertiary, #A89D93);
      margin-top: 1px;
    }

    @media (max-width: 560px) {
      .kpi-card {
        padding: 16px;
      }

      .kpi-value {
        font-size: 18px;
      }
    }
  `]
})
export class KpiCardComponent {
  @Input({ required: true }) label = '';
  @Input({ required: true }) value: string | number = '';
  @Input() themeColor: 'charges' | 'produits' | 'neutral' | 'primary' | 'success' | 'danger' = 'neutral';
  @Input() helpText?: string;

  themeClass = computed(() => `kpi-card--${this.themeColor}`);
  iconClass  = computed(() => `kpi-icon--${this.themeColor}`);
  valueClass = computed(() => {
    if (this.themeColor === 'success' || this.themeColor === 'produits') return 'kpi-value--success';
    if (this.themeColor === 'danger'  || this.themeColor === 'charges')  return 'kpi-value--danger';
    return '';
  });
}
