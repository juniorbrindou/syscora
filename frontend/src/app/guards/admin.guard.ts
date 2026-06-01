import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

export const adminGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  if (auth.user()?.role === 'admin') return true;
  inject(Router).navigate(['/dashboard']);
  return false;
};
