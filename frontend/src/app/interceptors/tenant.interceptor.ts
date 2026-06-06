import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { TenantStoreService } from '../services/tenant-store.service';

const BYPASS_URLS = ['/api/auth/login', '/api/auth/forgot-password', '/api/auth/reset-password'];

export const tenantInterceptor: HttpInterceptorFn = (req, next) => {
  if (BYPASS_URLS.some((url) => req.url.includes(url))) {
    return next(req);
  }

  const tenantStore = inject(TenantStoreService);
  const tenant = tenantStore.currentTenant();

  if (!tenant) {
    return next(req);
  }

  const modified = req.clone({
    setHeaders: { 'X-Tenant-ID': tenant.slug },
  });

  return next(modified);
};
