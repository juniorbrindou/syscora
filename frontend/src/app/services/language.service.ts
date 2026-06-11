import { Injectable, signal, computed } from '@angular/core';

const LANG_KEY = 'syscora_language';

export type Language = 'fr' | 'en';

@Injectable({ providedIn: 'root' })
export class LanguageService {
  private _lang = signal<Language>(this.loadLanguage());

  readonly currentLanguage = this._lang.asReadonly();
  
  // Computed property to display current language in uppercase (FR / EN)
  readonly displayLang = computed(() => this._lang().toUpperCase());

  constructor() {}

  private loadLanguage(): Language {
    try {
      if (typeof window !== 'undefined') {
        const stored = localStorage.getItem(LANG_KEY);
        if (stored === 'fr' || stored === 'en') {
          return stored;
        }
        // Fallback to browser language if available and supported
        const browserLang = navigator.language.split('-')[0];
        if (browserLang === 'en') {
          return 'en';
        }
      }
    } catch {
      // Ignore localStorage errors (e.g., in SSR or strict privacy mode)
    }
    return 'fr';
  }

  setLanguage(lang: Language): void {
    this._lang.set(lang);
    try {
      if (typeof window !== 'undefined') {
        localStorage.setItem(LANG_KEY, lang);
      }
    } catch {
      // Ignore
    }
  }

  toggleLanguage(): void {
    const nextLang = this._lang() === 'fr' ? 'en' : 'fr';
    this.setLanguage(nextLang);
  }
}
