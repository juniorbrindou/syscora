import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { formatNumber, registerLocaleData } from '@angular/common';
import localeFr from '@angular/common/locales/fr';

registerLocaleData(localeFr);

interface SocieteContexte {
  devise: string;
  symbole: string;
  decimales: number;
  pays: string;
  plan_comptable: string;
}

/** Devise et contexte régional de la société (FCFA/SYSCOHADA ou EUR/PCG). */
@Injectable({ providedIn: 'root' })
export class DeviseService {
  private http = inject(HttpClient);

  devise = signal('XOF');
  symbole = signal('F CFA');
  decimales = signal(0);
  pays = signal('CI');
  plan = signal('SYSCOHADA');
  /** Vrai pour les pays OHADA (RCCM / compte contribuable plutôt que SIRET / TVA UE). */
  ohada = () => this.plan() === 'SYSCOHADA';

  load(): void {
    this.http.get<{ data: SocieteContexte }>('/api/parametres-societe/contexte').subscribe({
      next: (r) => {
        const c = r.data;
        this.devise.set(c.devise);
        this.symbole.set(c.symbole);
        this.decimales.set(c.decimales);
        this.pays.set(c.pays);
        this.plan.set(c.plan_comptable);
      },
      error: () => {},
    });
  }

  /** Nombre au format français, sans symbole : « 202 500 » ou « 202 500,00 ». */
  nombre(v: number | string | null | undefined): string {
    if (v === null || v === undefined || v === '') return '';
    const d = this.decimales();
    return formatNumber(Number(v), 'fr-FR', `1.${d}-${d}`);
  }

  /** Montant avec symbole : « 202 500 F CFA ». */
  montant(v: number | string | null | undefined): string {
    const n = this.nombre(v);
    return n === '' ? '' : `${n} ${this.symbole()}`;
  }
}
