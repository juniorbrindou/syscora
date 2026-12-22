import { Component, inject, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormBuilder, Validators } from '@angular/forms';
import { AuthApiService } from '../../services/api/auth-api.service';
import { getApiErrorMessage } from '../../utils/api-error';

interface TenantSummary {
  slug: string;
  name: string;
  plan: string;
  status: string;
  expires_at?: string | null;
}

interface TenantsListData {
  tenants: TenantSummary[];
  total: number;
}

@Component({
  selector: 'app-superadmin',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './superadmin.html',
  styleUrl: './superadmin.css',
})
export class SuperAdminPage implements OnInit {
  private authApi = inject(AuthApiService);
  private fb = inject(FormBuilder);

  tenants = signal<TenantSummary[]>([]);
  loading = signal(false);
  actionLoading = signal<string | null>(null);
  error = signal('');
  successMsg = signal('');
  showCreateForm = signal(false);

  createForm = this.fb.group({
    name: ['', [Validators.required, Validators.minLength(2)]],
    slug: ['', [Validators.required, Validators.pattern(/^[a-z0-9-]+$/)]],
    plan: ['SYSCOHADA', Validators.required],
    admin_email: ['', [Validators.required, Validators.email]],
    admin_password: ['', [Validators.required, Validators.minLength(8)]],
    demo_data: [false],
  });

  ngOnInit(): void {
    this.loadTenants();
  }

  loadTenants(): void {
    this.loading.set(true);
    this.error.set('');
    this.authApi.getSuperadminTenants().subscribe({
      next: (res: any) => {
        const data: TenantsListData = res?.data ?? { tenants: [], total: 0 };
        this.tenants.set(data.tenants ?? []);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de charger les tenants.'));
        this.loading.set(false);
      },
    });
  }

  createTenant(): void {
    if (this.createForm.invalid) return;
    this.actionLoading.set('create');
    this.error.set('');
    this.successMsg.set('');

    this.authApi.createSuperadminTenant(this.createForm.value as any).subscribe({
      next: () => {
        this.successMsg.set('Tenant créé avec succès.');
        this.showCreateForm.set(false);
        this.createForm.reset({ plan: 'SYSCOHADA', demo_data: false });
        this.loadTenants();
        this.actionLoading.set(null);
      },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Erreur lors de la création du tenant.'));
        this.actionLoading.set(null);
      },
    });
  }

  suspend(slug: string): void {
    if (!confirm(`Suspendre « ${slug} » ? Tous ses utilisateurs perdent l'accès jusqu'à réactivation.`)) return;
    this.actionLoading.set(slug + ':suspend');
    this.error.set('');
    this.authApi.suspendTenant(slug).subscribe({
      next: () => { this.loadTenants(); this.actionLoading.set(null); },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, 'Impossible de suspendre.'));
        this.actionLoading.set(null);
      },
    });
  }

  activate(slug: string): void {
    this.actionLoading.set(slug + ':activate');
    this.error.set('');
    this.authApi.activateTenant(slug).subscribe({
      next: () => { this.loadTenants(); this.actionLoading.set(null); },
      error: (err: unknown) => {
        this.error.set(getApiErrorMessage(err, "Impossible d'activer."));
        this.actionLoading.set(null);
      },
    });
  }

  slugify(name: string): void {
    const slug = name
      .toLowerCase()
      .normalize('NFD')
      .replace(/[̀-ͯ]/g, '')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '');
    this.createForm.patchValue({ slug });
  }
}
