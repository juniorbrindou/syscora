import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';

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
        this.router.navigate(['/dashboard']);
      },
      error: (err: any) => {
        const detail = err.error?.detail ?? '';
        if (detail === 'EMAIL_NOT_VERIFIED') {
          this.emailNotVerified.set(true);
          this.error.set('Votre email n\'est pas encore vérifié. Consultez votre boîte mail.');
        } else {
          this.error.set(detail || 'Erreur de connexion. Vérifiez vos identifiants.');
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
