import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';
import { getApiErrorMessage, isEmailNotVerifiedError } from '../../utils/api-error';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class LoginPage {
  private fb = inject(FormBuilder);
  private api = inject(ApiService);
  private auth = inject(AuthService);
  private router = inject(Router);

  form = this.fb.group({
    email: ['admin@syscora.com', [Validators.required, Validators.email]],
    password: ['Admin@2024', Validators.required],
  });

  loading = signal(false);
  error = signal('');
  emailNotVerified = signal(false);
  resendLoading = signal(false);
  resendSuccess = signal(false);

  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.error.set('');
    this.emailNotVerified.set(false);
    this.resendSuccess.set(false);

    const { email, password } = this.form.value;
    this.api.login(email!, password!).subscribe({
      next: (token: any) => {
        this.auth.saveSession(token);
        this.loading.set(false);
        this.router.navigate(['/dashboard']);
      },
      error: (err: unknown) => {
        if (isEmailNotVerifiedError(err)) {
          this.emailNotVerified.set(true);
          this.error.set('Votre email n\'est pas encore vérifié. Consultez votre boîte mail.');
        } else {
          this.error.set(getApiErrorMessage(err, 'Erreur de connexion. Vérifiez vos identifiants.'));
        }
        this.loading.set(false);
      },
    });
  }

  resendVerification(): void {
    const email = this.form.get('email')?.value;
    if (!email) return;
    this.resendLoading.set(true);
    this.api.resendVerification(email).subscribe({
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
