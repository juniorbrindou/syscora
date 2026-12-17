import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { describe, expect, it } from 'vitest';
import { DeviseService } from './devise.service';
import { appliquerTvaParDefaut, defaultTvaId } from '../../utils/tva.utils';

const norm = (s: string) => s.replace(/[  ]/g, ' ');

describe('DeviseService', () => {
  const creer = () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    return TestBed.inject(DeviseService);
  };

  it('affiche les FCFA sans décimales, séparateur espace', () => {
    const d = creer();
    expect(norm(d.montant(202500))).toBe('202 500 F CFA');
  });

  it("affiche l'euro avec virgule décimale et espace des milliers", () => {
    const d = creer();
    d.decimales.set(2);
    d.symbole.set('€');
    expect(norm(d.montant(202500))).toBe('202 500,00 €');
  });
});

describe('TVA par défaut', () => {
  const taux = [
    { id: 1, taux: 0, libelle: 'Exonéré', is_active: true },
    { id: 2, taux: 9, libelle: '9%', is_active: true },
    { id: 3, taux: 18, libelle: '18%', is_active: true },
  ] as any[];

  it('choisit le taux normal (le plus élevé)', () => {
    expect(defaultTvaId(taux)).toBe(3);
    expect(defaultTvaId([])).toBe(0);
  });

  it('applique le taux aux seules lignes sans taux', () => {
    const lignes = [{ taux_tva_id: 0 }, { taux_tva_id: 2 }];
    appliquerTvaParDefaut(lignes, taux);
    expect(lignes.map(l => l.taux_tva_id)).toEqual([3, 2]);
  });
});
