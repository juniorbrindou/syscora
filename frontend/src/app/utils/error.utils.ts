import { HttpErrorResponse } from '@angular/common/http';

/**
 * Transforme un message d'erreur API en texte lisible pour un utilisateur non technique.
 *
 * Les erreurs de validation Pydantic arrivent sous la forme :
 *   "Champ 'body → siret' : Value error, Le SIRET doit contenir exactement 14 chiffres"
 * ou plusieurs erreurs séparées par " ; ".
 *
 * On n'expose que la partie humaine (après la virgule du type d'erreur).
 */
export function cleanApiError(raw: string | undefined | null, fallback = 'Une erreur est survenue.'): string {
  if (!raw) return fallback;

  // Plusieurs erreurs séparées par " ; "
  const parts = raw.split(/\s*;\s*/);

  const cleaned = parts.map(part => {
    // Motif : Champ 'body → field' : ErrorType, message humain
    const match = part.match(/Champ\s+'.*?'\s*:\s*[\w\s]+,\s*(.+)/i);
    if (match) return capitalize(match[1].trim());
    return part.trim();
  }).filter(Boolean);

  return cleaned.length ? cleaned.join(' ') : fallback;
}

/** Extrait le message le plus lisible d'une HttpErrorResponse. */
export function extractErrorMessage(err: HttpErrorResponse, fallback = 'Une erreur est survenue.'): string {
  const body = err.error;
  if (!body || typeof body !== 'object') return fallback;

  const raw: string | undefined = body.message ?? body.detail ?? body.error?.detail;
  return cleanApiError(raw, fallback);
}

function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
