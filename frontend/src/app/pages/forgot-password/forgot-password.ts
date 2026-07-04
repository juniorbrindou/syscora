import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AuthApiService } from '../../services/api/auth-api.service';
import { BrandService } from '../../services/brand.service';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-forgot-password',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './forgot-password.html',
  styleUrl: './forgot-password.css',
})
export class ForgotPasswordPage {
  private fb = inject(FormBuilder);
  private authApi = inject(AuthApiService);
  companyName = inject(BrandService).companyName;

  form = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
  });

  loading = signal(false);
  success = signal(false);
  error = signal('');

  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.error.set('');
    this.success.set(false);

    const { email } = this.form.value;
    this.authApi.forgotPassword(email!).subscribe({
      next: () => {
        this.success.set(true);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Une erreur est survenue lors de la demande.'));
        this.loading.set(false);
      },
    });
  }
}
