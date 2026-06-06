import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs/operators';
import { SuperAdminAuthService } from '../services/super-admin-auth.service';

export const superAdminGuard: CanActivateFn = () => {
  const auth = inject(SuperAdminAuthService);
  const router = inject(Router);

  if (auth.isAuthenticated()) return true;

  return auth.checkSession().pipe(
    map((session) => {
      if (session) return true;
      router.navigate(['/superadmin/login']);
      return false;
    }),
  );
};
