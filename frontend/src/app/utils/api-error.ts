/** Extrait le message d'erreur renvoyé par l'API Syscora (ErrorResponse). */
export function getApiErrorMessage(err: unknown, fallback = 'Une erreur est survenue'): string {
  const body = (err as { error?: { message?: string; detail?: string } })?.error;
  if (!body) return fallback;
  if (body.message) return body.message;
  if (typeof body.detail === 'string') return body.detail;
  return fallback;
}

export function isEmailNotVerifiedError(err: unknown): boolean {
  return getApiErrorMessage(err, '') === 'EMAIL_NOT_VERIFIED';
}
