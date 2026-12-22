import { Component, Input, signal } from '@angular/core';
import { Observable } from 'rxjs';
import { ExportFormat } from '../../models';

const FORMAT_LABELS: Record<ExportFormat, string> = {
  xlsx: 'Excel .xlsx',
  csv: 'CSV .csv',
};

@Component({
  selector: 'app-export-button',
  standalone: true,
  template: `
    <div class="export-wrapper">
      @if (formats.length === 1) {
        <button type="button" class="btn-export" (click)="exporter(formats[0])" [disabled]="loading()">
          @if (loading()) { <span class="spinner"></span> } @else {  }
          {{ label }}
        </button>
      } @else {
        <button type="button" class="btn-export" (click)="open.update(v => !v)" [disabled]="loading()">
          @if (loading()) { <span class="spinner"></span> } @else {  }
          {{ label }} <span class="caret">▾</span>
        </button>
        @if (open()) {
          <div class="dropdown">
            @for (f of formats; track f) {
              <button type="button" class="dropdown-item" (click)="exporter(f)">{{ formatLabel(f) }}</button>
            }
          </div>
        }
      }
      @if (error()) {
        <div class="export-toast">{{ error() }}</div>
      }
    </div>
  `,
  styles: [`
    .export-wrapper { position: relative; display: inline-block; }
    .btn-export { display: inline-flex; align-items: center; gap: 0.4rem; border: none; border-radius: 4px; padding: 0.5rem 1rem; cursor: pointer; font-weight: 500; background: var(--neutral-bg); color: var(--text-primary); }
    .btn-export:disabled { opacity: 0.5; cursor: not-allowed; }
    .icon { font-size: 0.85rem; }
    .caret { font-size: 0.7rem; }
    .dropdown { position: absolute; top: calc(100% + 4px); right: 0; background: var(--bg-card); border: 1px solid var(--border-light); border-radius: 4px; box-shadow: 0 4px 12px rgba(0,0,0,.12); z-index: 30; min-width: 140px; overflow: hidden; }
    .dropdown-item { display: block; width: 100%; text-align: left; border: none; background: none; padding: 0.55rem 0.9rem; cursor: pointer; font-size: 0.85rem; }
    .dropdown-item:hover { background: var(--neutral-bg); }
    .spinner { width: 14px; height: 14px; border: 2px solid var(--border-color); border-top-color: var(--primary); border-radius: 50%; animation: spin 0.8s linear infinite; display: inline-block; }
    @keyframes spin { to { transform: rotate(360deg); } }
    .export-toast { position: absolute; top: calc(100% + 4px); right: 0; background: var(--danger-bg); color: var(--danger); border-radius: 4px; padding: 0.5rem 0.8rem; font-size: 0.8rem; white-space: nowrap; z-index: 30; }
  `],
})
export class ExportButtonComponent {
  @Input() label = 'Exporter';
  @Input() formats: ExportFormat[] = ['xlsx'];
  @Input({ required: true }) exportFn!: (format: ExportFormat) => Observable<Blob>;
  @Input({ required: true }) filename!: string;

  loading = signal(false);
  open = signal(false);
  error = signal('');

  formatLabel(f: ExportFormat): string {
    return FORMAT_LABELS[f];
  }

  exporter(format: ExportFormat): void {
    this.open.set(false);
    this.loading.set(true);
    this.error.set('');
    this.exportFn(format).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `syscora-${this.filename}-${new Date().toISOString().slice(0, 10)}.${format}`;
        a.click();
        URL.revokeObjectURL(url);
        this.loading.set(false);
      },
      error: () => {
        this.error.set("Erreur lors de l'export");
        this.loading.set(false);
        setTimeout(() => this.error.set(''), 4000);
      },
    });
  }
}
