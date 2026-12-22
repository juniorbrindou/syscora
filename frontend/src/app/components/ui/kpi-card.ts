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
        @if (trendInfo(); as t) {
          <span class="kpi-trend" [ngClass]="t.colorClass">{{ t.arrow }} {{ t.text }}</span>
          <span class="kpi-help">vs mois précédent</span>
        } @else if (helpText) {
          <span class="kpi-help">{{ helpText }}</span>
        }
      </div>
    </div>
  `,
  styles: [`
    :host { display: block; }

    .kpi-card {
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 4px;
      padding: 16px;
      display: flex;
      align-items: flex-start;
      gap: 14px;
      width: 100%;
      min-height: 128px;
      box-sizing: border-box;
      position: relative;
      overflow: hidden;
      transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    /* le chiffre parle seul : ni pictogramme, ni liseré, ni survol */
    .kpi-icon {
      display: none !important;
      width: 36px;
      height: 36px;
      border-radius: 4px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      margin-top: 3px;
    }

    .kpi-icon--charges  { background: var(--danger-bg);  color: var(--danger); }
    .kpi-icon--produits { background: var(--success-bg); color: var(--success); }
    .kpi-icon--success  { background: var(--success-bg); color: var(--success); }
    .kpi-icon--danger   { background: var(--danger-bg);  color: var(--danger); }
    .kpi-icon--neutral  { background: var(--neutral-bg); color: var(--text-secondary); }
    .kpi-icon--primary  { background: var(--gold-light); color: var(--gold-dark); }

    .kpi-body {
      display: flex;
      flex-direction: column;
      min-width: 0;
      flex: 1;
      gap: 2px;
    }

    .kpi-label {
      font-size: 12.5px;
      font-weight: 500;
      color: var(--text-secondary);
      overflow-wrap: anywhere;
    }

    .kpi-value {
      font-family: var(--font-ui);
      font-variant-numeric: tabular-nums;
      font-size: clamp(17px, 1.45vw, 22px);
      font-weight: 600;
      padding-bottom: 6px;
      border-bottom: 3px double var(--border-color);
      color: var(--text-primary);
      letter-spacing: -0.02em;
      line-height: 1.1;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 100%;
    }

    .kpi-value--success { color: var(--success); }
    .kpi-value--danger  { color: var(--danger); }

    .kpi-trend {
      align-self: flex-start;
      font-size: 11px;
      font-weight: 600;
      padding: 1px 6px;
      border-radius: 4px;
      white-space: nowrap;
      line-height: 1.5;
      margin-top: 3px;
    }

    .kpi-trend--favorable   { background: var(--success-bg); color: var(--success); }
    .kpi-trend--unfavorable { background: var(--danger-bg);  color: var(--danger); }
    .kpi-trend--neutral     { background: var(--neutral-bg); color: var(--text-secondary); }

    .kpi-help {
      font-size: 11px;
      color: var(--text-tertiary);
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
  /** % de variation vs la période précédente. undefined/null = pas de badge affiché. */
  @Input() trend?: number | null;
  /** 'normal' : hausse = positif (produits, résultat). 'inverse' : hausse = négatif (charges). 'neutral' : jamais coloré (volumes). */
  @Input() trendPolarity: 'normal' | 'inverse' | 'neutral' = 'normal';

  themeClass = computed(() => `kpi-card--${this.themeColor}`);
  iconClass  = computed(() => `kpi-icon--${this.themeColor}`);
  valueClass = computed(() => {
    if (this.themeColor === 'success' || this.themeColor === 'produits') return 'kpi-value--success';
    if (this.themeColor === 'danger'  || this.themeColor === 'charges')  return 'kpi-value--danger';
    return '';
  });

  trendInfo = computed(() => {
    const t = this.trend;
    if (t === undefined || t === null) return null;

    const arrow = t > 0 ? '↗' : t < 0 ? '↘' : '→';
    const text = `${t > 0 ? '+' : ''}${t}%`;

    let colorClass = 'kpi-trend--neutral';
    if (this.trendPolarity !== 'neutral' && t !== 0) {
      const isFavorable = this.trendPolarity === 'inverse' ? t < 0 : t > 0;
      colorClass = isFavorable ? 'kpi-trend--favorable' : 'kpi-trend--unfavorable';
    }

    return { arrow, text, colorClass };
  });
}
