import { Component, ElementRef, Input, OnDestroy, ViewChild } from '@angular/core';
import * as echarts from 'echarts';

@Component({
  selector: 'app-chart-wrapper',
  standalone: true,
  template: `
    <div class="chart-card">
      <div class="card-header">
        <div>
          <h2>{{ title }}</h2>
          @if (subtitle) {
            <span class="card-subtitle">{{ subtitle }}</span>
          }
        </div>
        <ng-content select="[chart-controls]"></ng-content>
      </div>
      <div class="chart-container">
        <div #chartEl class="chart-area"></div>
      </div>
    </div>
  `,
  styles: [`
    .chart-card {
      background: var(--bg-card);
      border: 1px solid rgba(229, 231, 235, 0.7);
      border-radius: 4px;
      padding: 24px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.01), 0 2px 4px -1px rgba(0, 0, 0, 0.02);
      display: flex;
      flex-direction: column;
      height: 100%;
      width: 100%;
      min-width: 0;
    }

    .card-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      margin-bottom: 24px;
      border-bottom: 1px solid var(--border-light);
      padding-bottom: 16px;
    }

    .card-header h2 {
      font-size: 16px;
      font-weight: 700;
      color: var(--text-primary);
      letter-spacing: -0.01em;
    }

    .card-subtitle {
      font-size: 12px;
      color: var(--text-secondary);
      margin-top: 4px;
      display: block;
      font-weight: 400;
    }

    .chart-container {
      flex: 1;
      width: 100%;
      position: relative;
      min-width: 0;
    }

    .chart-area {
      height: 280px;
      width: 100%;
    }

    @media (max-width: 560px) {
      .chart-card {
        padding: 16px;
      }

      .card-header {
        margin-bottom: 16px;
        padding-bottom: 12px;
      }

      .chart-area {
        height: 220px;
      }
    }
  `]
})
export class ChartWrapperComponent implements OnDestroy {
  @ViewChild('chartEl') chartEl!: ElementRef;
  @Input({ required: true }) title = '';
  @Input() subtitle?: string;
  
  private chartInstance: any;
  private resizeListener?: () => void;

  @Input() set options(opts: any) {
    if (!opts) return;
    // Wait for the next tick to ensure ViewChild elementRef is loaded
    setTimeout(() => {
      this.initChart(opts);
    }, 0);
  }

  private initChart(opts: echarts.EChartsCoreOption): void {
    if (!this.chartEl) return;
    
    if (this.chartInstance) {
      this.chartInstance.setOption(opts, true);
      return;
    }

    this.chartInstance = echarts.init(this.chartEl.nativeElement);
    this.chartInstance.setOption(opts);

    this.resizeListener = () => {
      if (this.chartInstance) {
        this.chartInstance.resize();
      }
    };
    window.addEventListener('resize', this.resizeListener);
  }

  ngOnDestroy(): void {
    if (this.resizeListener) {
      window.removeEventListener('resize', this.resizeListener);
    }
    if (this.chartInstance) {
      this.chartInstance.dispose();
    }
  }
}
