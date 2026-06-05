import { Injectable, signal } from '@angular/core';
import { TenantInfo } from '../models';

const SESSION_KEY = 'syscora_tenant';

@Injectable({ providedIn: 'root' })
export class TenantStoreService {
  private _tenant = signal<TenantInfo | null>(this._loadFromSession());

  readonly currentTenant = this._tenant.asReadonly();

  setTenant(tenant: TenantInfo): void {
    this._tenant.set(tenant);
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(tenant));
  }

  clearTenant(): void {
    this._tenant.set(null);
    sessionStorage.removeItem(SESSION_KEY);
  }

  private _loadFromSession(): TenantInfo | null {
    try {
      const raw = sessionStorage.getItem(SESSION_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }
}
