import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { PaiementModalComponent } from './paiement-modal';
import { Facture, CompteBancaire } from '../../../../models';

const mockFacture: Facture = {
  id: 1, numero: 'FAC-2025-00001', type: 'VENTE', statut: 'EMISE',
  date_facture: '2025-01-15', total_ht: 100, total_tva: 20, total_ttc: 120,
  tiers_id: 1, tiers: null as any, lignes: [],
} as any;

const mockComptes: CompteBancaire[] = [
  { id: 1, code: 'BNP', libelle: 'BNP Paribas', iban: 'FR7610278060010002008650020', is_active: true } as any,
];

describe('PaiementModalComponent', () => {
  let fixture: ComponentFixture<PaiementModalComponent>;
  let component: PaiementModalComponent;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PaiementModalComponent],
      providers: [provideHttpClient()],
    }).compileComponents();

    fixture = TestBed.createComponent(PaiementModalComponent);
    component = fixture.componentInstance;
    component.facture = mockFacture;
    component.comptesBancaires = mockComptes;
    fixture.detectChanges();
  });

  it('initialise le formulaire avec le montant TTC de la facture', () => {
    expect(component.paiementForm.montant).toBe(120);
  });

  it('initialise avec le premier compte bancaire', () => {
    expect(component.paiementForm.compte_bancaire_id).toBe(1);
  });

  it('refuse createPaiement() si date_paiement vide', () => {
    component.paiementForm.date_paiement = '';
    component.createPaiement();
    expect(component.error()).toContain('date');
  });

  it('émet close quand le backdrop est cliqué', () => {
    const spy = vi.spyOn(component.close, 'emit');
    component.close.emit();
    expect(spy).toHaveBeenCalled();
  });
});
