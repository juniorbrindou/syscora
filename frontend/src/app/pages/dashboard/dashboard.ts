import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RapportsApiService } from '../../services/api/rapports-api.service';
import { ComptaApiService } from '../../services/api/compta-api.service';
import { EcritureAnalytique, EvolutionItem, KPIs, RepartitionItem } from '../../models';
import { KpiCardComponent } from '../../components/ui/kpi-card';
import { ChartWrapperComponent } from '../../components/ui/chart-wrapper';
import { axeTypeBadgeClass } from '../../utils/axe-badge';

export type EvolutionGranularite = 'MOIS' | 'TRIMESTRE' | 'ANNEE';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [DatePipe, KpiCardComponent, ChartWrapperComponent],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.css',
})
export class DashboardPage implements OnInit {
  private rapportsApi = inject(RapportsApiService);
  private comptaApi = inject(ComptaApiService);

  kpis = signal<KPIs | null>(null);
  recentEcritures = signal<EcritureAnalytique[]>([]);
  evolutionData = signal<EvolutionItem[]>([]);
  repartitionData = signal<RepartitionItem[]>([]);
  loading = signal(true);
  error = signal('');
  chartsError = signal('');
  emptyKpis = computed(() => !this.kpis());
  emptyCharts = computed(() => this.evolutionData().length === 0 && this.repartitionData().length === 0);

  // Sélecteur de période du graphique d'évolution
  granularite = signal<EvolutionGranularite>('MOIS');
  selectedYear = signal<number>(new Date().getFullYear());
  availableYears: number[] = (() => {
    const y = new Date().getFullYear();
    return [y - 1, y, y + 1];
  })();

  // Formatted KPI text fields computed reactively from signals
  totalChargesText = computed(() => {
    const k = this.kpis();
    return k ? `${k.total_charges.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €` : '0,00 €';
  });

  totalProduitsText = computed(() => {
    const k = this.kpis();
    return k ? `${k.total_produits.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €` : '0,00 €';
  });

  resultatText = computed(() => {
    const k = this.kpis();
    return k ? `${k.resultat.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €` : '0,00 €';
  });

  resultatTheme = computed(() => {
    const k = this.kpis();
    return k && k.resultat >= 0 ? 'success' as const : 'danger' as const;
  });

  ngOnInit(): void {
    let pending = 4;
    const done = () => {
      pending -= 1;
      if (pending <= 0) this.loading.set(false);
    };

    this.rapportsApi.getKPIs().subscribe({
      next: (k) => { this.kpis.set(k); done(); },
      error: () => { this.error.set('Impossible de charger les KPIs.'); done(); },
    });
    this.comptaApi.getEcritures(0, 8).subscribe({
      next: (e) => { this.recentEcritures.set(e); done(); },
      error: () => { done(); },
    });
    this.rapportsApi.getEvolution({ granularite: this.granularite(), annee: this.selectedYear() }).subscribe({
      next: (ev) => { this.evolutionData.set(ev); done(); },
      error: () => { this.chartsError.set('Impossible de charger les graphiques.'); done(); },
    });
    this.rapportsApi.getRepartition().subscribe({
      next: (r: any) => { this.repartitionData.set(r); done(); },
      error: () => { this.chartsError.set('Impossible de charger les graphiques.'); done(); },
    });
  }

  setGranularite(g: EvolutionGranularite): void {
    if (this.granularite() === g) return;
    this.granularite.set(g);
    this.reloadEvolution();
  }

  setYear(y: number): void {
    if (this.selectedYear() === y) return;
    this.selectedYear.set(y);
    this.reloadEvolution();
  }

  private reloadEvolution(): void {
    this.rapportsApi.getEvolution({ granularite: this.granularite(), annee: this.selectedYear() }).subscribe({
      next: (ev) => this.evolutionData.set(ev),
      error: () => this.chartsError.set('Impossible de charger les graphiques.'),
    });
  }

  // Reactive ECharts options automatically derived from signals
  evolutionOptions = computed(() => {
    const data = this.evolutionData();
    if (!data.length) return null;

    return {
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#0d111d',
        borderColor: 'rgba(255, 255, 255, 0.08)',
        borderWidth: 1,
        textStyle: { color: '#f9fafb', fontSize: 12 },
        shadowColor: 'rgba(0, 0, 0, 0.15)',
        shadowBlur: 10,
        formatter: (params: any[]) =>
          `<div style="font-weight: 700; margin-bottom: 4px; color: #9ca3af;">${params[0].name}</div>` +
          params.map((p: any) => `${p.marker} ${p.seriesName}: <span style="font-weight:700;color:#ffffff">${p.value.toLocaleString('fr-FR')} €</span>`).join('<br>'),
      },
      legend: {
        data: ['Charges', 'Produits'],
        textStyle: { color: '#64748b', fontSize: 12, fontWeight: 500 },
        top: 0,
        right: 10,
        icon: 'circle'
      },
      grid: { left: 16, right: 16, bottom: 8, top: 40, containLabel: true },
      xAxis: {
        type: 'category',
        data: data.map((d) => d.mois),
        axisLine: { lineStyle: { color: '#e2e8f0' } },
        axisTick: { show: false },
        axisLabel: { color: '#64748b', fontSize: 11, margin: 10 },
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#64748b', fontSize: 11, formatter: (v: number) => v >= 1000 ? `${v / 1000}k` : v },
        splitLine: { lineStyle: { color: '#f1f5f9' } },
        axisLine: { show: false },
      },
      series: [
        {
          name: 'Charges',
          type: 'line',
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 3.5, color: '#6366f1' },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(99, 102, 241, 0.22)' },
                { offset: 1, color: 'rgba(99, 102, 241, 0)' }
              ]
            }
          },
          data: data.map((d) => d.charges),
        },
        {
          name: 'Produits',
          type: 'line',
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 3.5, color: '#10b981' },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(16, 185, 129, 0.22)' },
                { offset: 1, color: 'rgba(16, 185, 129, 0)' }
              ]
            }
          },
          data: data.map((d) => d.produits),
        },
      ],
    };
  });

  repartitionOptions = computed(() => {
    const data = this.repartitionData();
    if (!data.length) return null;

    const colors = ['#6366f1', '#8b5cf6', '#06b6d4', '#10b981', '#f59e0b', '#ef4444'];
    return {
      tooltip: {
        trigger: 'item',
        backgroundColor: '#0d111d',
        borderColor: 'rgba(255, 255, 255, 0.08)',
        borderWidth: 1,
        textStyle: { color: '#f9fafb', fontSize: 12 },
        shadowColor: 'rgba(0, 0, 0, 0.15)',
        shadowBlur: 10,
        formatter: (p: any) => `${p.marker} <span style="color:#9ca3af">${p.name}</span><br><b style="color:#ffffff">${p.value.toLocaleString('fr-FR')} €</b> (${p.percent}%)`,
      },
      legend: {
        orient: 'horizontal',
        bottom: 0,
        left: 'center',
        textStyle: { color: '#64748b', fontSize: 11, fontWeight: 500 },
        itemWidth: 10,
        itemHeight: 10,
        gap: 12,
      },
      color: colors,
      series: [
        {
          type: 'pie',
          radius: ['45%', '70%'],
          center: ['50%', '42%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 6,
            borderColor: '#ffffff',
            borderWidth: 2,
          },
          label: { show: false },
          emphasis: { label: { show: false } },
          data: data.map((d) => ({ name: d.axe, value: d.montant })),
        },
      ],
    };
  });

  formatMontant(value: number, sens: string): string {
    const sign = sens === 'DEBIT' ? '-' : '+';
    return `${sign}${value.toLocaleString('fr-FR', { minimumFractionDigits: 2 })} €`;
  }

  axeBadgeClass(type: string | undefined): string {
    return axeTypeBadgeClass(type);
  }
}
