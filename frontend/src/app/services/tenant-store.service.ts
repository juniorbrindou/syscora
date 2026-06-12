import { Injectable, signal } from '@angular/core';
import { TenantInfo } from '../models';

@Injectable({ providedIn: 'root' })
export class TenantStoreService {
  private _tenant = signal<TenantInfo | null>(null);

  readonly currentTenant = this._tenant.asReadonly();

  setTenant(tenant: TenantInfo): void {
    this._tenant.set(tenant);
  }

  clearTenant(): void {
    this._tenant.set(null);
  }
}
