import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { DatePipe, UpperCasePipe } from '@angular/common';
import { AuthApiService } from '../../services/api/auth-api.service';
import { AdminApiService } from '../../services/api/admin-api.service';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [ReactiveFormsModule, DatePipe, UpperCasePipe],
  templateUrl: './profile.html',
  styleUrl: './profile.css',
})
export class ProfilePage implements OnInit {
  private fb = inject(FormBuilder);
  private authApi = inject(AuthApiService);
  private adminApi = inject(AdminApiService);
  private auth = inject(AuthService);

  activeTab = signal<'profil' | 'permissions' | 'tenant' | 'audit'>('profil');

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

  // Password helpers
  showCurrentPassword = signal(false);
  showNewPassword = signal(false);
  showConfirmPassword = signal(false);
  passwordStrength = signal<{ score: number; label: string; class: string }>({ score: 0, label: '', class: '' });

  // Tenant helpers
  tenantInfo = signal<any>(null);
  tenantLoading = signal(false);

  // Audit helpers
  auditLogs = signal<any[]>([]);
  auditLoading = signal(false);
  auditSkip = signal(0);
  auditLimit = 15;
  auditTotal = signal(0);

  // Permissions helpers
  permissionSearchQuery = signal('');

  currentUser = computed(() => this.auth.user());

  userInitials = computed(() => {
    const name = this.currentUser()?.full_name ?? '';
    return name.split(' ').slice(0, 2).map(n => n[0]).join('').toUpperCase() || '?';
  });

  roleLabel = computed(() => {
    const roles: Record<string, string> = { admin: 'Administrateur', comptable: 'Comptable', manager: 'Manager' };
    return roles[this.currentUser()?.role ?? ''] ?? 'Utilisateur';
  });

  hasAuditRead = computed(() => {
    const perms = this.currentUser()?.permissions ?? [];
    return perms.includes('audit.read');
  });

  allPermissionsMapped = computed(() => {
    const perms = this.currentUser()?.permissions ?? [];
    return perms.map(p => ({
      key: p,
      name: this.mapPermissionName(p),
      category: this.mapPermissionCategory(p)
    })).sort((a, b) => a.category.localeCompare(b.category) || a.name.localeCompare(b.name));
  });

  filteredPermissions = computed(() => {
    const query = this.permissionSearchQuery().toLowerCase().trim();
    const list = this.allPermissionsMapped();
    if (!query) return list;
    return list.filter(p =>
      p.name.toLowerCase().includes(query) ||
      p.key.toLowerCase().includes(query) ||
      p.category.toLowerCase().includes(query)
    );
  });

  ngOnInit(): void {
    const user = this.auth.user();
    if (user) {
      this.infoForm.patchValue({
        full_name: user.full_name,
        email: user.email,
      });
    }
    this.loadTenantInfo();
    this.loadAuditLogs();
  }

  setTab(tab: 'profil' | 'permissions' | 'tenant' | 'audit'): void {
    this.activeTab.set(tab);
    if (tab === 'audit' && this.auditLogs().length === 0) {
      this.loadAuditLogs();
    }
  }

  toggleCurrentPassword(): void { this.showCurrentPassword.update(v => !v); }
  toggleNewPassword(): void { this.showNewPassword.update(v => !v); }
  toggleConfirmPassword(): void { this.showConfirmPassword.update(v => !v); }

  onNewPasswordInput(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    this.checkPasswordStrength(value);
  }

  checkPasswordStrength(password: string): void {
    if (!password) {
      this.passwordStrength.set({ score: 0, label: '', class: '' });
      return;
    }
    let score = 0;
    if (password.length >= 8) score++;
    if (/[A-Z]/.test(password)) score++;
    if (/[0-9]/.test(password)) score++;
    if (/[^A-Za-z0-9]/.test(password)) score++;

    let label = 'Faible';
    let className = 'strength-weak';
    if (score === 3) {
      label = 'Moyen';
      className = 'strength-medium';
    } else if (score >= 4) {
      label = 'Très Fort';
      className = 'strength-strong';
    }
    this.passwordStrength.set({ score, label, class: className });
  }

  loadTenantInfo(): void {
    this.tenantLoading.set(true);
    this.authApi.getTenantInfo().subscribe({
      next: (res: any) => {
        this.tenantInfo.set(res.data);
        this.tenantLoading.set(false);
      },
      error: () => {
        this.tenantLoading.set(false);
      }
    });
  }

  loadAuditLogs(): void {
    if (!this.hasAuditRead()) return;
    this.auditLoading.set(true);
    this.adminApi.getAuditLogs(this.auditSkip(), this.auditLimit).subscribe({
      next: (res: any) => {
        this.auditLogs.set(res.data ?? []);
        this.auditTotal.set(res.meta?.total ?? 0);
        this.auditLoading.set(false);
      },
      error: () => {
        this.auditLoading.set(false);
      }
    });
  }

  nextAuditPage(): void {
    if (this.auditSkip() + this.auditLimit < this.auditTotal()) {
      this.auditSkip.update(s => s + this.auditLimit);
      this.loadAuditLogs();
    }
  }

  prevAuditPage(): void {
    if (this.auditSkip() - this.auditLimit >= 0) {
      this.auditSkip.update(s => s - this.auditLimit);
      this.loadAuditLogs();
    }
  }

  onPermissionSearch(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    this.permissionSearchQuery.set(value);
  }

  submitInfo(): void {
    if (this.infoForm.invalid) return;
    this.infoLoading.set(true);
    this.infoSuccess.set('');
    this.infoError.set('');

    const { full_name, email } = this.infoForm.value;
    this.authApi.updateMe({ full_name: full_name!, email: email! }).subscribe({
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
    this.authApi.changePassword(current_password!, new_password!).subscribe({
      next: () => {
        this.passwordSuccess.set('Mot de passe mis à jour avec succès.');
        this.passwordLoading.set(false);
        this.passwordForm.reset();
        this.passwordStrength.set({ score: 0, label: '', class: '' });
      },
      error: (err: any) => {
        this.passwordError.set(err.error?.detail ?? 'Erreur lors du changement de mot de passe.');
        this.passwordLoading.set(false);
      },
    });
  }

  mapPermissionName(key: string): string {
    const names: Record<string, string> = {
      'dashboard.read': 'Consulter le tableau de bord',
      'ecritures.read': 'Lire les écritures analytiques',
      'ecritures.write': 'Saisir/Modifier des écritures analytiques',
      'ecritures.delete': 'Supprimer des écritures analytiques',
      'comptes.read': 'Consulter les comptes analytiques',
      'comptes.write': 'Créer/Modifier des comptes analytiques',
      'comptes.delete': 'Supprimer des comptes analytiques',
      'axes.read': 'Consulter les axes analytiques',
      'axes.write': 'Créer/Modifier des axes analytiques',
      'axes.delete': 'Supprimer des axes analytiques',
      'grand_livre.read': 'Consulter le Grand Livre (général)',
      'grand_livre.write': 'Saisir des écritures de journal (GL)',
      'tiers.read': 'Consulter les tiers (Clients/Fournisseurs)',
      'tiers.write': 'Créer/Modifier des tiers',
      'tiers.delete': 'Supprimer des tiers',
      'factures.read': 'Consulter les factures',
      'factures.write': 'Créer et émettre des factures',
      'factures.delete': 'Annuler/Archiver des factures',
      'budgets.read': 'Consulter les budgets',
      'budgets.write': 'Créer, réviser ou modifier les budgets',
      'tresorerie.read': 'Consulter la trésorerie et les comptes',
      'tresorerie.write': 'Importer des relevés et faire le rapprochement',
      'periodes.read': 'Consulter les périodes comptables',
      'periodes.write': 'Clôturer ou réouvrir des périodes',
      'rapports.read': 'Générer les rapports financiers (Balance, Bilan, P&L)',
      'pcg.read': 'Consulter le Plan Comptable Général (PCG)',
      'pcg.write': 'Configurer le plan comptable général',
      'analytique.read': 'Consulter la ventilation analytique',
      'analytique.write': 'Saisir/Modifier les règles de ventilation',
      'users.read': 'Consulter la liste des collaborateurs',
      'users.write': 'Gérer les collaborateurs et leurs habilitations',
      'audit.read': 'Consulter le journal d\'audit de sécurité',
      'exercice.read': 'Consulter les exercices comptables',
      'exercice.write': 'Créer ou modifier les exercices comptables',
      'exercice.cloture': 'Déclencher la clôture annuelle d\'un exercice',
      'export.read': 'Exporter des données (FEC, Excel, CSV)',
    };
    return names[key] ?? key;
  }

  mapPermissionCategory(key: string): string {
    if (key.startsWith('ecritures') || key.startsWith('comptes') || key.startsWith('axes') || key.startsWith('analytique')) {
      return 'Comptabilité Analytique';
    }
    if (key.startsWith('grand_livre') || key.startsWith('pcg') || key.startsWith('exercice') || key.startsWith('periodes') || key.startsWith('rapports')) {
      return 'Comptabilité Générale';
    }
    if (key.startsWith('tiers') || key.startsWith('factures')) {
      return 'Ventes & Tiers';
    }
    if (key.startsWith('tresorerie')) {
      return 'Trésorerie';
    }
    if (key.startsWith('users') || key.startsWith('audit')) {
      return 'Administration & Sécurité';
    }
    if (key.startsWith('dashboard') || key.startsWith('export')) {
      return 'Système & Exports';
    }
    return 'Autre';
  }

  formatAction(action: string): string {
    const acts: Record<string, string> = {
      'CREATE': 'Création',
      'UPDATE': 'Modification',
      'DELETE': 'Suppression',
      'LOGIN': 'Connexion',
      'LOGOUT': 'Déconnexion',
      'EXPORT': 'Exportation'
    };
    return acts[action] ?? action;
  }
}

