import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { catchError, throwError } from 'rxjs';

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  return next(req).pipe(
    catchError((err: HttpErrorResponse) => {
      // Map new standardized error envelope's human readable message to old 'detail' format
      // for seamless backward compatibility across all frontend components.
      if (err.error && typeof err.error === 'object') {
        const body = err.error as any;
        if (body.message && !body.detail) {
          body.detail = body.message;
        }
      }
      return throwError(() => err);
    })
  );
};
