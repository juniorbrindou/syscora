import { HttpInterceptorFn } from '@angular/common/http';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  // Automatically include cookies with every API request (secures CSRF/CORS cases)
  const authReq = req.clone({ withCredentials: true });
  return next(authReq);
};
