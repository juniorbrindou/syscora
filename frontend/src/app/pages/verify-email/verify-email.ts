import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { getApiErrorMessage } from '../../utils/api-error';

@Component({
  selector: 'app-verify-email',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './verify-email.html',
  styleUrl: './verify-email.css',
})
export class VerifyEmailPage implements OnInit {
  private api    = inject(ApiService);
  private route  = inject(ActivatedRoute);
  private router = inject(Router);

  state = signal<'loading' | 'success' | 'error'>('loading');
  errorMsg = signal('');

  ngOnInit(): void {
    const token = this.route.snapshot.queryParams['token'];
    if (!token) {
      this.state.set('error');
      this.errorMsg.set('Lien de vérification invalide ou manquant.');
      return;
    }

    this.api.verifyEmail(token).subscribe({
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
