import { Component, OnInit, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [ReactiveFormsModule],
  templateUrl: './profile.html',
  styleUrl: './profile.css',
})
export class ProfilePage implements OnInit {
  private fb = inject(FormBuilder);
  private api = inject(ApiService);
  private auth = inject(AuthService);

  infoForm = this.fb.group({
    full_name: ['', Validators.required],
    email: ['', [Validators.required, Validators.email]],
  });

  passwordForm = this.fb.group({
    current_password: ['', Validators.required],
    new_password: ['', [Validators.required, Validators.minLength(8)]],
    confirm_password: ['', Validators.required],
  }, {
    validators: (group: any) => {
      const pass = group.get('new_password')?.value;
      const confirm = group.get('confirm_password')?.value;
      return pass === confirm ? null : { mismatch: true };
    }
  });

  infoLoading = signal(false);
  infoSuccess = signal('');
  infoError = signal('');

  passwordLoading = signal(false);
  passwordSuccess = signal('');
  passwordError = signal('');

  ngOnInit(): void {
    const user = this.auth.user();
    if (user) {
      this.infoForm.patchValue({
        full_name: user.full_name,
        email: user.email,
      });
    }
  }

  submitInfo(): void {
    if (this.infoForm.invalid) return;
    this.infoLoading.set(true);
    this.infoSuccess.set('');
    this.infoError.set('');

    const { full_name, email } = this.infoForm.value;
    this.api.updateMe({ full_name: full_name!, email: email! }).subscribe({
      next: (updatedUser: any) => {
        this.auth.updateUser(updatedUser);
        this.infoSuccess.set('Informations personnelles mises à jour avec succès.');
        this.infoLoading.set(false);
      },
      error: (err: any) => {
        this.infoError.set(err.error?.detail ?? 'Erreur lors de la mise à jour des informations.');
        this.infoLoading.set(false);
      },
    });
  }

  submitPassword(): void {
    if (this.passwordForm.invalid) return;
    this.passwordLoading.set(true);
    this.passwordSuccess.set('');
    this.passwordError.set('');

    const { current_password, new_password } = this.passwordForm.value;
    this.api.changePassword(current_password!, new_password!).subscribe({
      next: () => {
        this.passwordSuccess.set('Mot de passe mis à jour avec succès.');
        this.passwordLoading.set(false);
        this.passwordForm.reset();
      },
      error: (err: any) => {
        this.passwordError.set(err.error?.detail ?? 'Erreur lors du changement de mot de passe.');
        this.passwordLoading.set(false);
      },
    });
  }
}
