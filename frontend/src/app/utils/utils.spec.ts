import '@angular/compiler';
import { describe, it, expect, beforeEach } from 'vitest';
import { HttpErrorResponse, HttpRequest } from '@angular/common/http';
import { cleanApiError, extractErrorMessage } from './error.utils';
import { getApiErrorMessage, isEmailNotVerifiedError } from './api-error';
import { readCookie, withCsrfHeader } from './csrf.utils';
import { axeTypeBadgeClass } from './axe-badge';
import { appliquerTvaParDefaut, defaultTvaId } from './tva.utils';

describe('cleanApiError', () => {
  it('extrait la partie lisible d\'une erreur de validation Pydantic', () => {
    expect(cleanApiError("Champ 'body → siret' : Value error, le SIRET doit contenir 14 chiffres"))
      .toBe('Le SIRET doit contenir 14 chiffres');
  });
  it('concatène plusieurs erreurs', () => {
    const out = cleanApiError("Champ 'body → a' : Value error, premier ; Champ 'body → b' : Value error, second");
    expect(out).toContain('Premier');
    expect(out).toContain('Second');
  });
  it('laisse passer un message simple', () => {
    expect(cleanApiError('Facture introuvable')).toBe('Facture introuvable');
  });
  it('retombe sur le message par défaut', () => {
    expect(cleanApiError(null)).toBe('Une erreur est survenue.');
    expect(cleanApiError('', 'Oups')).toBe('Oups');
  });
});

describe('extractErrorMessage', () => {
  it('lit message, detail ou error.detail', () => {
    expect(extractErrorMessage(new HttpErrorResponse({ status: 400, error: { message: 'KO' } }))).toBe('KO');
    expect(extractErrorMessage(new HttpErrorResponse({ status: 400, error: { detail: 'D' } }))).toBe('D');
    expect(extractErrorMessage(new HttpErrorResponse({ status: 400, error: { error: { detail: 'E' } } }))).toBe('E');
  });
  it('corps absent ou texte brut → repli', () => {
    expect(extractErrorMessage(new HttpErrorResponse({ status: 500 }))).toBe('Une erreur est survenue.');
    expect(extractErrorMessage(new HttpErrorResponse({ status: 502, error: '<html>' }), 'Panne')).toBe('Panne');
  });
});

describe('getApiErrorMessage / isEmailNotVerifiedError', () => {
  it('priorité à message puis detail', () => {
    expect(getApiErrorMessage({ error: { message: 'M', detail: 'D' } })).toBe('M');
    expect(getApiErrorMessage({ error: { detail: 'D' } })).toBe('D');
    expect(getApiErrorMessage({ error: { detail: [{ x: 1 }] } }, 'repli')).toBe('repli');
    expect(getApiErrorMessage(undefined, 'repli')).toBe('repli');
  });
  it('détecte EMAIL_NOT_VERIFIED', () => {
    expect(isEmailNotVerifiedError({ error: { message: 'EMAIL_NOT_VERIFIED' } })).toBe(true);
    expect(isEmailNotVerifiedError({ error: { message: 'autre' } })).toBe(false);
  });
});

describe('CSRF', () => {
  beforeEach(() => {
    document.cookie = 'csrf_token=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
  });
  it('readCookie renvoie null si absent, la valeur décodée sinon', () => {
    expect(readCookie('csrf_token')).toBeNull();
    document.cookie = 'csrf_token=abc%20123; path=/';
    expect(readCookie('csrf_token')).toBe('abc 123');
  });
  it('ajoute l\'en-tête sur les méthodes modifiantes uniquement', () => {
    document.cookie = 'csrf_token=tok; path=/';
    for (const m of ['POST', 'PUT', 'PATCH', 'DELETE']) {
      expect(withCsrfHeader(new HttpRequest(m as any, '/api/x', {})).headers.get('X-CSRF-Token')).toBe('tok');
    }
    expect(withCsrfHeader(new HttpRequest('GET', '/api/x')).headers.has('X-CSRF-Token')).toBe(false);
  });
  it('n\'ajoute rien sans cookie', () => {
    expect(withCsrfHeader(new HttpRequest('POST', '/api/x', {})).headers.has('X-CSRF-Token')).toBe(false);
  });
});

describe('axeTypeBadgeClass', () => {
  it.each([
    ['PROJET', 'badge--axe-projet'],
    ['CENTRE_COUT', 'badge--axe-centre-cout'],
    ['DEPARTEMENT', 'badge--axe-departement'],
    ['AUTRE', 'badge--neutral'],
    [undefined, 'badge--neutral'],
  ])('%s → %s', (type, cls) => expect(axeTypeBadgeClass(type as any)).toBe(cls));
});

describe('TVA par défaut', () => {
  const taux = [{ id: 1, taux: 0 }, { id: 3, taux: 18 }, { id: 2, taux: 9 }] as any;
  it('retient le taux le plus élevé', () => expect(defaultTvaId(taux)).toBe(3));
  it('liste vide → 0', () => expect(defaultTvaId([])).toBe(0));
  it('ne remplit que les lignes sans taux', () => {
    const lignes = [{ taux_tva_id: 0 }, { taux_tva_id: 2 }];
    appliquerTvaParDefaut(lignes, taux);
    expect(lignes.map(l => l.taux_tva_id)).toEqual([3, 2]);
  });
  it('sans taux disponible, ne touche à rien', () => {
    const lignes = [{ taux_tva_id: 0 }];
    appliquerTvaParDefaut(lignes, []);
    expect(lignes[0].taux_tva_id).toBe(0);
  });
});
