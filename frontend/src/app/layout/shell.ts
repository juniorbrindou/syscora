import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { ApiService } from '../services/api.service';
import { User, MenuItem } from '../models';

@Component({
  selector: 'app-shell',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './shell.html',
  styleUrl: './shell.css',
})
export class Shell implements OnInit {
  private auth = inject(AuthService);
  private api = inject(ApiService);

  user: User | null = null;
  menus = signal<MenuItem[]>([]);

  ngOnInit(): void {
    this.user = this.auth.user();
    this.loadMenu();
  }

  loadMenu(): void {
    this.api.getMenu().subscribe({
      next: (m) => this.menus.set(m),
      error: () => {}
    });
  }

  logout(): void {
    this.auth.logout();
  }

  get userInitials(): string {
    if (!this.user?.full_name) return '?';
    return this.user.full_name
      .split(' ')
      .slice(0, 2)
      .map((n) => n[0])
      .join('')
      .toUpperCase();
  }
}
