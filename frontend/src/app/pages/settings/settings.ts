import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterOutlet, RouterLink, RouterLinkActive, Router } from '@angular/router';
import { RapportsApiService } from '../../services/api/rapports-api.service';
import { MenuItem } from '../../models';

@Component({
  selector: 'app-settings',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <div class="page-header">
      <div>
        <h1>Paramétrage</h1>
        <p class="subtitle">Configuration de l'application et de votre société</p>
      </div>
    </div>

    <div class="settings-container">
      <div class="settings-tabs">
        @for (tab of tabs(); track tab.ref) {
          <a [routerLink]="tab.uri"
             routerLinkActive="active"
             class="tab-item"
             [attr.data-tooltip]="getTooltip(tab.ref)">
            {{ tab.label }}
          </a>
        }
      </div>

      <div class="settings-content">
        <router-outlet></router-outlet>
      </div>
    </div>
  `,
  styles: [`
    .page-header { margin-bottom: 1.5rem; }
    .subtitle { margin: 0.35rem 0 0; color: var(--text-secondary); font-size: 0.85rem; }
    .settings-container { display: flex; flex-direction: column; gap: 1rem; }
    .settings-tabs { display: flex; flex-wrap: wrap; gap: 0.5rem; border-bottom: 1px solid var(--border-light); padding-bottom: 0px; }
    .tab-item { 
      padding: 0.75rem 1.25rem; 
      color: var(--text-secondary); 
      text-decoration: none; 
      font-weight: 500; 
      font-size: 0.9rem;
      border-bottom: 2px solid transparent;
      transition: all 0.2s;
      margin-bottom: -1px;
    }
    .tab-item:hover { color: var(--text-primary); border-bottom-color: var(--border-color); }
    .tab-item.active { color: var(--primary); border-bottom-color: var(--primary); }
    .settings-content { padding-top: 1rem; min-width: 0; }
    @media (max-width: 760px) {
      .settings-tabs { flex-wrap: nowrap; overflow-x: auto; -webkit-overflow-scrolling: touch; scrollbar-width: none; }
      .settings-tabs::-webkit-scrollbar { display: none; }
      .tab-item { flex: 0 0 auto; white-space: nowrap; padding: 0.7rem 0.9rem; }
    }
  `]
})
export class SettingsPage implements OnInit {
  private api = inject(RapportsApiService);
  private router = inject(Router);
  tabs = signal<MenuItem[]>([]);

  ngOnInit() {
    this.api.getMenu().subscribe({
      next: (menus) => {
        const settingsMenu = menus.find(m => m.ref === 'settings');
        if (settingsMenu && settingsMenu.sub_menu && settingsMenu.sub_menu.length > 0) {
          this.tabs.set(settingsMenu.sub_menu);
          if (this.router.url === '/settings') {
            const firstTabUri = settingsMenu.sub_menu[0].uri;
            if (firstTabUri) {
              this.router.navigateByUrl(firstTabUri as string);
            }
          }
        }
      }
    });
  }

  getTooltip(ref: string): string {
    const tips: Record<string, string> = {
      'pcg': "Plan Comptable Général : Liste des comptes de l'entreprise.",
      'comptes': "Comptes Analytiques : Ventilation pour la comptabilité analytique.",
      'axes': "Axes Analytiques : Sections et départements d'analyse.",
      'users': "Gestion des accès et rôles des utilisateurs.",
      'audit': "Journal d'audit : Historique des actions de l'application.",
      'parametres-societe': "Informations légales et fiscales de la société.",
      'exercices': "Gestion des exercices comptables et de leurs clôtures."
    };
    return tips[ref] || '';
  }
}
