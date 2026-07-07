import { HttpInterceptorFn } from '@angular/common/http';
import { withCsrfHeader } from '../utils/csrf.utils';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  return next(withCsrfHeader(req.clone({ withCredentials: true })));
};
