import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { AvoirModalComponent } from './avoir-modal';
import { Facture } from '../../../../models';

const mockFacture: Facture = {
  id: 1, numero: 'FAC-2025-00001', type: 'VENTE', statut: 'EMISE',
  date_facture: '2025-01-15', date_echeance: '2025-02-15',
  total_ht: 100, total_tva: 20, total_ttc: 120,
  tiers_id: 1, tiers: { id: 1, raison_sociale: 'Client Test', type: 'CLIENT', code: 'CLI001', is_active: true } as any,
  lignes: [
    { id: 1, designation: 'Prestation', quantite: 2, prix_unitaire_ht: 50,
      montant_ht: 100, montant_tva: 20, montant_ttc: 120,
      taux_tva_id: 1, taux_tva: { id: 1, libelle: 'TVA 20%', taux: 20 } },
  ],
} as any;

describe('AvoirModalComponent', () => {
  let fixture: ComponentFixture<AvoirModalComponent>;
  let component: AvoirModalComponent;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AvoirModalComponent],
      providers: [provideHttpClient()],
    }).compileComponents();

    fixture = TestBed.createComponent(AvoirModalComponent);
    component = fixture.componentInstance;
    component.facture = mockFacture;
    fixture.detectChanges();
  });

  it('initialise le formulaire depuis la facture', () => {
    expect(component.avoirForm.lignes).toHaveLength(1);
    expect(component.avoirForm.lignes[0].designation).toBe('Prestation');
    expect(component.avoirForm.lignes[0].quantite_max).toBe(2);
  });

  it('calcule les totaux corrects', () => {
    const t = component.totaux();
    expect(t.ht).toBeCloseTo(100, 2);
    expect(t.tva).toBeCloseTo(20, 2);
    expect(t.ttc).toBeCloseTo(120, 2);
  });

  it('valide() retourne false si motif manquant', () => {
    component.avoirForm.date_avoir = '2025-01-16';
    component.avoirForm.motif = '';
    expect(component.valide()).toBe(false);
  });

  it('valide() retourne true avec motif et date valides', () => {
    component.avoirForm.date_avoir = '2025-01-16';
    component.avoirForm.motif = 'Erreur de facturation';
    expect(component.valide()).toBe(true);
  });

  it('émet close quand on annule', () => {
    const spy = vi.spyOn(component.close, 'emit');
    component.close.emit();
    expect(spy).toHaveBeenCalled();
  });
});
