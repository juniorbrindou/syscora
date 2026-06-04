import { Injectable, signal, effect, inject } from '@angular/core';
import { DOCUMENT } from '@angular/common';

export type Theme = 'light' | 'dark';

@Injectable({ providedIn: 'root' })
export class ThemeService {
  private doc = inject(DOCUMENT);

  private _theme = signal<Theme>(
    (this.doc.defaultView?.localStorage.getItem('syscora-theme') as Theme) ?? 'light'
  );

  readonly theme = this._theme.asReadonly();

  constructor() {
    effect(() => {
      const t = this._theme();
      this.doc.documentElement.setAttribute('data-theme', t);
      this.doc.defaultView?.localStorage.setItem('syscora-theme', t);
    });
  }

  toggle(): void {
    this._theme.update(t => (t === 'light' ? 'dark' : 'light'));
  }
}
