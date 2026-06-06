import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { ApiService } from './api.service';

describe('ApiService — règles répartition', () => {
  let service: ApiService;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ApiService);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => httpMock.verify());

  it('getReglesRepartition appelle GET /api/regles-repartition', () => {
    service.getReglesRepartition().subscribe(res => {
      expect(res.data.length).toBe(1);
      expect(res.data[0].libelle).toBe('Test');
    });
    const req = httpMock.expectOne(r => r.url === '/api/regles-repartition');
    expect(req.request.method).toBe('GET');
    req.flush({
      data: [{ id: 1, libelle: 'Test', type_cle: 'FIXE', is_active: true, lignes: [] }],
      meta: { total: 1, skip: 0, limit: 100 },
    });
  });

  it('simulerRepartition envoie POST avec période', () => {
    service.simulerRepartition(3, { date_debut: '2026-01-01T00:00:00' }).subscribe(res => {
      expect(res.nb_traitees).toBe(2);
    });
    const req = httpMock.expectOne('/api/regles-repartition/3/simuler');
    expect(req.request.method).toBe('POST');
    expect(req.request.body.date_debut).toBe('2026-01-01T00:00:00');
    req.flush({
      data: { nb_cibles: 2, nb_traitees: 2, nb_ignorees: 0, montant_total: 100, previews: [], warnings: [] },
      success: true,
    });
  });
});
