import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { NgClass, DatePipe } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { User, Role } from '../../models';

@Component({
  selector: 'app-users',
  standalone: true,
  imports: [ReactiveFormsModule, NgClass, DatePipe],
  templateUrl: './users.html',
  styleUrl: './users.css',
})
export class UsersPage implements OnInit {
  private api = inject(ApiService);
  private fb = inject(FormBuilder);

  // Core signals
  usersList = signal<User[]>([]);
  totalUsers = signal(0);
  skip = signal(0);
  limit = signal(15);
  submitting = signal(false);
  error = signal('');

  // Modals signals
  showModal = signal(false);
  showPasswordModal = signal(false);
  editUser = signal<User | null>(null);

  // Filter signals
  searchQuery = signal('');
  roleFilter = signal<string>('ALL');

  // Stats computed using signals
  usersCount = computed(() => this.usersList().length);
  adminsCount = computed(() => this.usersList().filter(u => u.role === 'admin').length);
  managersCount = computed(() => this.usersList().filter(u => u.role === 'manager').length);
  comptablesCount = computed(() => this.usersList().filter(u => u.role === 'comptable').length);

  // Filtered and paginated list (client-side filtering for immediate feedback, backed by api pagination)
  filteredUsers = computed(() => {
    let list = this.usersList();
    const query = this.searchQuery().toLowerCase().trim();
    const role = this.roleFilter();

    if (query) {
      list = list.filter(
        (u) =>
          u.full_name.toLowerCase().includes(query) ||
          u.email.toLowerCase().includes(query)
      );
    }

    if (role !== 'ALL') {
      list = list.filter((u) => u.role === role);
    }

    return list;
  });

  readonly roleOptions: { value: Role; label: string }[] = [
    { value: 'admin', label: 'Administrateur' },
    { value: 'manager', label: 'Manager' },
    { value: 'comptable', label: 'Comptable' },
  ];

  // Forms
  form = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    full_name: ['', [Validators.required, Validators.maxLength(100)]],
    role: ['comptable' as Role, Validators.required],
    password: [''],
  });

  passwordForm = this.fb.group({
    new_password: ['', [Validators.required, Validators.minLength(6)]],
  });

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.api.getUsers(this.skip(), this.limit()).subscribe({
      next: (res) => {
        this.usersList.set(res.data);
        this.totalUsers.set(res.meta.total);
      },
      error: (err) => {
        console.error('Erreur de chargement des utilisateurs:', err);
      }
    });
  }

  onSearch(event: Event): void {
    const input = event.target as HTMLInputElement;
    this.searchQuery.set(input.value);
  }

  onRoleFilterChange(event: Event): void {
    const select = event.target as HTMLSelectElement;
    this.roleFilter.set(select.value);
  }

  // Modals operations
  openCreate(): void {
    this.editUser.set(null);
    this.form.reset({
      email: '',
      full_name: '',
      role: 'comptable',
      password: '',
    });
    // Password is required when creating a user
    this.form.get('password')?.setValidators([Validators.required, Validators.minLength(6)]);
    this.form.get('password')?.updateValueAndValidity();
    
    this.error.set('');
    this.showModal.set(true);
  }

  openEdit(u: User): void {
    this.editUser.set(u);
    this.form.reset({
      email: u.email,
      full_name: u.full_name,
      role: u.role,
      password: '',
    });
    // Password is not required when updating details
    this.form.get('password')?.clearValidators();
    this.form.get('password')?.updateValueAndValidity();

    this.error.set('');
    this.showModal.set(true);
  }

  openResetPassword(u: User): void {
    this.editUser.set(u);
    this.passwordForm.reset({
      new_password: '',
    });
    this.error.set('');
    this.showPasswordModal.set(true);
  }

  closeModal(): void {
    this.showModal.set(false);
  }

  closePasswordModal(): void {
    this.showPasswordModal.set(false);
  }

  // Submit methods
  submit(): void {
    if (this.form.invalid) return;
    this.submitting.set(true);
    this.error.set('');

    const formVal = this.form.value;
    const isEdit = !!this.editUser();

    if (isEdit) {
      // For editing: extract schemas.UserUpdate compatible fields
      const payload = {
        email: formVal.email || undefined,
        full_name: formVal.full_name || undefined,
        role: formVal.role || undefined,
      };
      const id = this.editUser()!.id;

      this.api.updateUser(id, payload).subscribe({
        next: () => {
          this.load();
          this.showModal.set(false);
          this.submitting.set(false);
        },
        error: (err) => {
          this.error.set(err.error?.message ?? 'Erreur lors de la modification');
          this.submitting.set(false);
        },
      });
    } else {
      // For creating: needs all fields including password
      const payload = {
        email: formVal.email!,
        full_name: formVal.full_name!,
        role: formVal.role!,
        password: formVal.password!,
      };

      this.api.createUser(payload).subscribe({
        next: () => {
          this.load();
          this.showModal.set(false);
          this.submitting.set(false);
        },
        error: (err) => {
          this.error.set(err.error?.message ?? 'Erreur lors de la création');
          this.submitting.set(false);
        },
      });
    }
  }

  submitPasswordReset(): void {
    if (this.passwordForm.invalid || !this.editUser()) return;
    this.submitting.set(true);
    this.error.set('');

    const id = this.editUser()!.id;
    const payload = {
      new_password: this.passwordForm.value.new_password!,
    };

    this.api.resetUserPassword(id, payload).subscribe({
      next: () => {
        this.showPasswordModal.set(false);
        this.submitting.set(false);
      },
      error: (err) => {
        this.error.set(err.error?.message ?? 'Erreur lors de la réinitialisation');
        this.submitting.set(false);
      },
    });
  }

  toggleActive(u: User): void {
    this.api.updateUser(u.id, { is_active: !u.is_active }).subscribe({
      next: () => {
        this.load();
      },
      error: (err) => {
        console.error('Erreur lors du changement de statut:', err);
      }
    });
  }

  roleBadgeClass(role: Role): string {
    return {
      admin: 'badge--admin',
      manager: 'badge--manager',
      comptable: 'badge--comptable'
    }[role] || 'badge--neutral';
  }

  roleLabel(role: Role): string {
    return {
      admin: 'Administrateur',
      manager: 'Manager',
      comptable: 'Comptable'
    }[role] || role;
  }

  // Pagination helpers
  prevPage(): void {
    if (this.skip() > 0) {
      this.skip.update(s => Math.max(0, s - this.limit()));
      this.load();
    }
  }

  nextPage(): void {
    if (this.skip() + this.limit() < this.totalUsers()) {
      this.skip.update(s => s + this.limit());
      this.load();
    }
  }

  get currentPage(): number {
    return Math.floor(this.skip() / this.limit()) + 1;
  }

  get totalPages(): number {
    return Math.ceil(this.totalUsers() / this.limit()) || 1;
  }
}
