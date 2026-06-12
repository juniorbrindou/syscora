import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { SuperAdminAuthService } from '../../services/super-admin-auth.service';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-superadmin-login',
  standalone: true,
  imports: [ReactiveFormsModule],
  templateUrl: './superadmin-login.html',
  styleUrl: './superadmin-login.css',
})
export class SuperAdminLoginPage {
  private fb = inject(FormBuilder);
  private auth = inject(SuperAdminAuthService);
  private router = inject(Router);

  form = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', Validators.required],
  });

  loading = signal(false);
  error = signal('');

  submit(): void {
    if (this.form.invalid) return;
    this.loading.set(true);
    this.error.set('');
    const { email, password } = this.form.value;
    this.auth.login(email!, password!).subscribe({
      next: () => {
        this.loading.set(false);
        this.router.navigate(['/superadmin']);
      },
      error: (err: any) => {
        this.error.set(getApiErrorMessage(err, 'Connexion impossible.'));
        this.loading.set(false);
      },
    });
  }
}
