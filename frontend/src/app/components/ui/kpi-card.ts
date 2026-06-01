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
        <span class="kpi-value" [ngClass]="valueClass()">
          {{ value }}
        </span>
        @if (helpText) {
          <span class="kpi-help">{{ helpText }}</span>
        }
      </div>
    </div>
  `,
  styles: [`
    .kpi-card {
      background: #ffffff;
      border: 1px solid rgba(229, 231, 235, 0.7);
      border-radius: 12px;
      padding: 20px;
      display: flex;
      align-items: flex-start;
      gap: 16px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.01), 0 2px 4px -1px rgba(0, 0, 0, 0.02);
      transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.22s cubic-bezier(0.16, 1, 0.3, 1);
      position: relative;
      overflow: hidden;
      width: 100%;
    }

    .kpi-card:hover {
      transform: translateY(-4px);
      box-shadow: 0 12px 24px -8px rgba(0, 0, 0, 0.08), 0 4px 12px -2px rgba(0, 0, 0, 0.03);
    }

    .kpi-card--charges { border-left: 4px solid #ef4444; }
    .kpi-card--produits { border-left: 4px solid #10b981; }
    .kpi-card--neutral { border-left: 4px solid #6b7280; }
    .kpi-card--primary { border-left: 4px solid #6366f1; }
    .kpi-card--success { border-left: 4px solid #10b981; }
    .kpi-card--danger { border-left: 4px solid #ef4444; }

    .kpi-icon {
      width: 42px;
      height: 42px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .kpi-icon--charges { background: #fef2f2; color: #ef4444; }
    .kpi-icon--produits { background: #f0fdf4; color: #10b981; }
    .kpi-icon--success { background: #f0fdf4; color: #10b981; }
    .kpi-icon--danger { background: #fef2f2; color: #ef4444; }
    .kpi-icon--neutral { background: #f8fafc; border: 1px solid #e2e8f0; color: #64748b; }
    .kpi-icon--primary { background: #eef2ff; color: #6366f1; }

    .kpi-body {
      display: flex;
      flex-direction: column;
      min-width: 0;
      flex: 1;
    }

    .kpi-label {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: #94a3b8;
      margin-bottom: 4px;
    }

    .kpi-value {
      font-size: 22px;
      font-weight: 700;
      color: #0f172a;
      letter-spacing: -0.02em;
      line-height: 1.2;
    }

    .kpi-value--success { color: #10b981; }
    .kpi-value--danger { color: #ef4444; }

    .kpi-help {
      font-size: 11px;
      color: #64748b;
      margin-top: 4px;
      font-weight: 500;
    }
  `]
})
export class KpiCardComponent {
  @Input({ required: true }) label = '';
  @Input({ required: true }) value: string | number = '';
  @Input() themeColor: 'charges' | 'produits' | 'neutral' | 'primary' | 'success' | 'danger' = 'neutral';
  @Input() helpText?: string;

  themeClass = computed(() => `kpi-card--${this.themeColor}`);
  iconClass = computed(() => `kpi-icon--${this.themeColor}`);
  valueClass = computed(() => {
    if (this.themeColor === 'success') return 'kpi-value--success';
    if (this.themeColor === 'danger') return 'kpi-value--danger';
    return '';
  });
}
