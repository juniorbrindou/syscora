import { Injectable, inject, signal } from '@angular/core';
import { CompteAnalytique, AxeAnalytique, CompteGeneral } from '../models';
import { ComptaApiService } from './api/compta-api.service';

@Injectable({ providedIn: 'root' })
export class ReferenceDataStore {
  private comptaApi = inject(ComptaApiService);

  private _comptesAnalytiques = signal<CompteAnalytique[]>([]);
  private _axesAnalytiques = signal<AxeAnalytique[]>([]);
  private _comptesGeneraux = signal<CompteGeneral[]>([]);
  
  private loaded = false;

  readonly comptesAnalytiques = this._comptesAnalytiques.asReadonly();
  readonly axesAnalytiques = this._axesAnalytiques.asReadonly();
  readonly comptesGeneraux = this._comptesGeneraux.asReadonly();

  loadAll(force = false): void {
    if (this.loaded && !force) return;
    
    this.comptaApi.getComptes().subscribe((c: any) => this._comptesAnalytiques.set(c.filter((x: any) => x.is_active)));
    this.comptaApi.getAxes().subscribe((a: any) => this._axesAnalytiques.set(a.filter((x: any) => x.is_active)));
    this.comptaApi.getComptesGeneraux({ limit: 1000 }).subscribe((c: any) => this._comptesGeneraux.set(c.data.filter((x: any) => x.is_active)));
    
    this.loaded = true;
  }
  
  refresh(): void {
    this.loadAll(true);
  }
}
