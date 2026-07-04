import { Injectable, signal } from '@angular/core';

const BRAND_URL = '/api/parametres-societe/brand';
const DEFAULT_NAME = 'Syscora';

@Injectable({ providedIn: 'root' })
export class BrandService {
  companyName = signal(DEFAULT_NAME);
  private loaded = false;

  async load(): Promise<void> {
    if (this.loaded) return;
    this.loaded = true;
    try {
      const res = await fetch(BRAND_URL);
      if (!res.ok) return;
      const body = await res.json();
      const nom = body?.data?.nom;
      if (nom) this.companyName.set(nom);
    } catch {
      // garde le repli 'Syscora'
    }
  }
}
