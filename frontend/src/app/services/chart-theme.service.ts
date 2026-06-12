import { Injectable, inject } from '@angular/core';
import { ThemeService } from './theme.service';
import { EChartsOption } from 'echarts';

@Injectable({ providedIn: 'root' })
export class ChartThemeService {
  private themeService = inject(ThemeService);

  getColors(): string[] {
    const isDark = this.themeService.theme() === 'dark';
    return isDark ? [
      '#d4af37', // primary
      '#a68c30', // secondary
      '#10b981', // success
      '#ef4444', // danger
      '#3b82f6', // info
      '#8b5cf6', // purple
    ] : [
      '#0f2e24', // primary (vert très foncé)
      '#d4af37', // accent doré
      '#059669', // success
      '#dc2626', // danger
      '#2563eb', // info
      '#7c3aed', // purple
    ];
  }

  getTextColor(): string {
    return this.themeService.theme() === 'dark' ? '#cbd5e1' : '#334155';
  }

  getSplitLineColor(): string {
    return this.themeService.theme() === 'dark' ? '#334155' : '#e2e8f0';
  }

  applyTheme(option: EChartsOption): EChartsOption {
    const textColor = this.getTextColor();
    const splitLineColor = this.getSplitLineColor();
    const colors = this.getColors();

    const applyToAxis = (axis: any) => {
      if (!axis) return;
      if (Array.isArray(axis)) {
        axis.forEach(a => applyToAxis(a));
      } else {
        if (!axis.axisLabel) axis.axisLabel = {};
        axis.axisLabel.color = textColor;
        
        if (!axis.splitLine) axis.splitLine = {};
        if (!axis.splitLine.lineStyle) axis.splitLine.lineStyle = {};
        axis.splitLine.lineStyle.color = splitLineColor;
      }
    };

    if (option.xAxis) applyToAxis(option.xAxis);
    if (option.yAxis) applyToAxis(option.yAxis);
    
    if (option.legend) {
      if (Array.isArray(option.legend)) {
        option.legend.forEach(l => { if (!l.textStyle) l.textStyle = {}; l.textStyle.color = textColor; });
      } else {
        if (!option.legend.textStyle) option.legend.textStyle = {};
        option.legend.textStyle.color = textColor;
      }
    }
    
    if (option.title) {
        if (Array.isArray(option.title)) {
            option.title.forEach(t => { if (!t.textStyle) t.textStyle = {}; t.textStyle.color = textColor; });
        } else {
            if (!option.title.textStyle) option.title.textStyle = {};
            option.title.textStyle.color = textColor;
        }
    }

    if (!option.color) {
      option.color = colors;
    }

    return option;
  }
}
