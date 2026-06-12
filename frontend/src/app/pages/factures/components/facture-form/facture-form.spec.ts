import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { FactureFormComponent } from './facture-form';
import { TauxTVA, Tiers } from '../../../../models';

const mockTiers: Tiers[] = [
  { id: 1, code: 'CLI001', raison_sociale: 'Client Test', type: 'CLIENT', is_active: true } as any,
];

const mockTauxTVA: TauxTVA[] = [
  { id: 1, libelle: 'TVA 20%', taux: 20, is_active: true } as any,
  { id: 2, libelle: 'TVA 0%', taux: 0, is_active: true } as any,
];

describe('FactureFormComponent', () => {
  let fixture: ComponentFixture<FactureFormComponent>;
  let component: FactureFormComponent;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FactureFormComponent],
      providers: [provideHttpClient()],
    }).compileComponents();

    fixture = TestBed.createComponent(FactureFormComponent);
    component = fixture.componentInstance;
    component.tiers = mockTiers;
    component.tauxTVA = mockTauxTVA;
    fixture.detectChanges();
  });

  it('initialise avec une ligne et type VENTE', () => {
    expect(component.form.type).toBe('VENTE');
    expect(component.form.lignes).toHaveLength(1);
  });

  it('calcule les totaux HT après calcLigne()', () => {
    component.form.lignes[0].quantite = 2;
    component.form.lignes[0].prix_unitaire_ht = 50;
    component.form.lignes[0].taux_tva_id = 1;
    component.calcLigne(0);
    expect(component.totalHT).toBeCloseTo(100, 2);
    expect(component.totalTTC).toBeCloseTo(120, 2);
  });

  it('addLigne() ajoute une ligne supplémentaire', () => {
    component.addLigne();
    expect(component.form.lignes).toHaveLength(2);
  });

  it('removeLigne() supprime la ligne sélectionnée', () => {
    component.addLigne();
    component.removeLigne(0);
    expect(component.form.lignes).toHaveLength(1);
  });

  it('save() avec tiers_id manquant définit formError', () => {
    component.form.tiers_id = '';
    component.save();
    expect(component.formError()).toContain('tiers');
  });

  it('setFormType() bascule le type', () => {
    component.setFormType('ACHAT');
    expect(component.form.type).toBe('ACHAT');
  });

  it('tiersOptions() retourne les options formatées', () => {
    const opts = component.tiersOptions();
    expect(opts).toHaveLength(1);
    expect(opts[0].label).toBe('Client Test');
  });
});
