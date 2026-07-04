import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthApiService } from '../../services/api/auth-api.service';
import { AuthService } from '../../services/auth.service';
import { BrandService } from '../../services/brand.service';
import { TenantInfo, TenantListResponse, LoginResponse } from '../../models';
import { getApiErrorMessage, isEmailNotVerifiedError } from '../../utils/api-error';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, CommonModule],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class LoginPage {
  private fb = inject(FormBuilder);
  private authApi = inject(AuthApiService);
  private auth = inject(AuthService);
  private router = inject(Router);
  private brandService = inject(BrandService);
  companyName = this.brandService.companyName;

  form = this.fb.group({
    email: ['admin@syscora.com', [Validators.required, Validators.email]],
    password: ['Admin@2024', Validators.required],
  });

  loading = signal(false);
  error = signal('');
  emailNotVerified = signal(false);
  resendLoading = signal(false);
  resendSuccess = signal(false);

  hasLogo = signal(true);
  logoSrc = '/api/parametres-societe/logo';
  onLogoError(): void { this.hasLogo.set(false); }

  // Multi-tenant : sélecteur de société
  tenants = signal<TenantInfo[]>([]);
  showTenantSelector = signal(false);

  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.error.set('');
    this.emailNotVerified.set(false);
    this.resendSuccess.set(false);
    this.showTenantSelector.set(false);

    const { email, password } = this.form.value;
    this.authApi.login(email!, password!).subscribe({
      next: (res: any) => {
        this.loading.set(false);
        // Cas multi-tenant : le backend retourne une liste de sociétés
        if (res?.data?.tenants) {
          const list = (res.data as TenantListResponse).tenants;
          if (list.length === 0) {
            this.error.set('Aucune société accessible. Contactez votre administrateur.');
            return;
          }
          this.tenants.set(list);
          this.showTenantSelector.set(true);
          return;
        }
        // Cas mono-tenant ou déjà résolu
        if (res?.data?.user) {
          const loginResp = res.data as LoginResponse;
          const tenant: TenantInfo = { slug: 'default', name: 'Société', plan: 'PCG', status: 'active' };
          this.auth.saveSession(loginResp, tenant);
          this.router.navigate(['/dashboard']);
        }
      },
      error: (err: unknown) => {
        if (isEmailNotVerifiedError(err)) {
          this.emailNotVerified.set(true);
          this.error.set("Votre email n'est pas encore vérifié. Consultez votre boîte mail.");
        } else {
          this.error.set(getApiErrorMessage(err, 'Erreur de connexion. Vérifiez vos identifiants.'));
        }
        this.loading.set(false);
      },
    });
  }

  selectTenant(tenant: TenantInfo): void {
    this.loading.set(true);
    this.error.set('');

    const { email, password } = this.form.value;
    this.authApi.loginWithTenant(email!, password!, tenant.slug).subscribe({
      next: (res: any) => {
        this.loading.set(false);
        if (res?.data?.user) {
          this.auth.saveSession(res.data as LoginResponse, tenant);
          this.router.navigate(['/dashboard']);
        }
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Connexion échouée. Veuillez réessayer.'));
        this.loading.set(false);
      },
    });
  }

  resendVerification(): void {
    const email = this.form.get('email')?.value;
    if (!email) return;
    this.resendLoading.set(true);
    this.authApi.resendVerification(email).subscribe({
      next: () => {
        this.resendSuccess.set(true);
        this.resendLoading.set(false);
      },
      error: () => {
        this.resendSuccess.set(true);
        this.resendLoading.set(false);
      },
    });
  }
}
