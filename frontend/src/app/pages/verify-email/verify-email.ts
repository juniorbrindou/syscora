import { Component, OnInit, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AuthApiService } from '../../services/api/auth-api.service';
import { BrandService } from '../../services/brand.service';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-verify-email',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './verify-email.html',
  styleUrl: './verify-email.css',
})
export class VerifyEmailPage implements OnInit {
  private authApi = inject(AuthApiService);
  private route  = inject(ActivatedRoute);
  private router = inject(Router);
  private fb     = inject(FormBuilder);
  companyName = inject(BrandService).companyName;

  state = signal<'form' | 'loading' | 'success' | 'error'>('form');
  errorMsg = signal('');
  token = signal('');

  form = this.fb.group({
    new_password: ['', [Validators.required, Validators.minLength(8)]],
    confirm_password: ['', Validators.required],
  });

  ngOnInit(): void {
    const token = this.route.snapshot.queryParams['token'];
    if (!token) {
      this.state.set('error');
      this.errorMsg.set('Lien de vérification invalide ou manquant.');
      return;
    }
    this.token.set(token);
  }

  submit(): void {
    if (this.form.invalid || !this.token()) return;

    const { new_password, confirm_password } = this.form.value;
    if (new_password !== confirm_password) {
      this.errorMsg.set('Les mots de passe ne correspondent pas.');
      return;
    }

    this.state.set('loading');
    this.errorMsg.set('');

    this.authApi.verifyEmail(this.token(), new_password!).subscribe({
      next: () => {
        this.state.set('success');
        setTimeout(() => this.router.navigate(['/login']), 3000);
      },
      error: (err: unknown) => {
        this.state.set('error');
        this.errorMsg.set(getApiErrorMessage(err, 'Lien invalide, expiré ou déjà utilisé.'));
      },
    });
  }
}
