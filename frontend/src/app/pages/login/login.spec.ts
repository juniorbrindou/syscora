import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { LoginPage } from './login';

describe('LoginPage', () => {
  let httpMock: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [LoginPage],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    }).compileComponents();
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => httpMock.verify());

  it('should create', () => {
    const fixture = TestBed.createComponent(LoginPage);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('should show email not verified message on 403 EMAIL_NOT_VERIFIED', () => {
    const fixture = TestBed.createComponent(LoginPage);
    fixture.detectChanges();

    fixture.componentInstance.form.setValue({
      email: 'user@test.com',
      password: 'Test@1234',
    });
    fixture.componentInstance.submit();

    const req = httpMock.expectOne('/api/auth/login');
    req.flush(
      { success: false, message: 'EMAIL_NOT_VERIFIED', data: null },
      { status: 403, statusText: 'Forbidden' },
    );
    fixture.detectChanges();

    expect(fixture.componentInstance.emailNotVerified()).toBe(true);
    expect(fixture.componentInstance.error()).toContain('vérifié');
  });
});
