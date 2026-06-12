import { Routes } from '@angular/router';
import { authGuard } from './guards/auth.guard';
import { adminGuard } from './guards/admin.guard';
import { superAdminGuard } from './guards/super-admin.guard';

export const routes: Routes = [
  { path: '', redirectTo: '/dashboard', pathMatch: 'full' },
  {
    path: 'login',
    loadComponent: () => import('./pages/login/login').then((m) => m.LoginPage),
  },
  {
    path: 'forgot-password',
    loadComponent: () => import('./pages/forgot-password/forgot-password').then((m) => m.ForgotPasswordPage),
  },
  {
    path: 'reset-password',
    loadComponent: () => import('./pages/reset-password/reset-password').then((m) => m.ResetPasswordPage),
  },
  {
    path: 'verify-email',
    loadComponent: () => import('./pages/verify-email/verify-email').then((m) => m.VerifyEmailPage),
  },
  {
    path: '',
    loadComponent: () => import('./layout/shell').then((m) => m.Shell),
    canActivate: [authGuard],
    children: [
      {
        path: 'dashboard',
        loadComponent: () => import('./pages/dashboard/dashboard').then((m) => m.DashboardPage),
      },
      // ── Comptabilité analytique ───────────────────────────────────────────
      {
        path: 'ecritures',
        loadComponent: () => import('./pages/ecritures/ecritures').then((m) => m.EcrituresPage),
      },
      {
        path: 'comptes',
        loadComponent: () => import('./pages/comptes/comptes').then((m) => m.ComptesPage),
      },
      {
        path: 'axes',
        loadComponent: () => import('./pages/axes/axes').then((m) => m.AxesPage),
      },
      {
        path: 'sections',
        loadComponent: () => import('./pages/sections/sections').then((m) => m.SectionsPage),
      },
      {
        path: 'regles-repartition',
        loadComponent: () => import('./pages/regles-repartition/regles-repartition').then((m) => m.ReglesRepartitionPage),
      },
      // ── Grand Livre ───────────────────────────────────────────────────────
      {
        path: 'grand-livre',
        loadComponent: () => import('./pages/grand-livre/grand-livre').then((m) => m.GrandLivrePage),
      },
      {
        path: 'lettrage',
        loadComponent: () => import('./pages/lettrage/lettrage').then((m) => m.LettragePage),
      },
      // ── Tiers ─────────────────────────────────────────────────────────────
      {
        path: 'tiers',
        loadComponent: () => import('./pages/tiers/tiers').then((m) => m.TiersPage),
      },
      // ── Facturation ───────────────────────────────────────────────────────
      {
        path: 'factures',
        loadComponent: () => import('./pages/factures/factures').then((m) => m.FacturesPage),
      },
      {
        path: 'articles',
        loadComponent: () => import('./pages/articles/articles').then((m) => m.ArticlesPage),
      },
      {
        path: 'devis',
        loadComponent: () => import('./pages/devis/devis').then((m) => m.DevisPage),
      },
      {
        path: 'factures-recurrentes',
        loadComponent: () => import('./pages/factures-recurrentes/factures-recurrentes').then((m) => m.FacturesRecurrentesPage),
      },
      {
        path: 'avoirs',
        loadComponent: () => import('./pages/avoirs/avoirs').then((m) => m.AvoirsPage),
      },
      {
        path: 'relances',
        loadComponent: () => import('./pages/relances/relances').then((m) => m.RelancesPage),
      },
      // ── Budget ────────────────────────────────────────────────────────────
      {
        path: 'budgets',
        loadComponent: () => import('./pages/budgets/budgets').then((m) => m.BudgetsPage),
      },
      {
        path: 'periodes',
        loadComponent: () => import('./pages/periodes/periodes').then((m) => m.PeriodesPage),
      },
      {
        path: 'exercices',
        loadComponent: () => import('./pages/exercices/exercices').then((m) => m.ExercicesPage),
      },
      {
        path: 'tresorerie',
        loadComponent: () => import('./pages/tresorerie/tresorerie').then((m) => m.TresoreriePage),
      },
      // ── Rapports ─────────────────────────────────────────────────────────
      {
        path: 'rapports',
        loadComponent: () => import('./pages/rapports/rapports').then((m) => m.RapportsPage),
      },
      {
        path: 'rapports-analytiques',
        loadComponent: () => import('./pages/rapports-analytiques/rapports-analytiques').then((m) => m.RapportsAnalytiquesPage),
      },
      // ── Administration ────────────────────────────────────────────────────
      {
        path: 'settings',
        loadComponent: () => import('./pages/settings/settings').then((m) => m.SettingsPage),
        children: [
          {
            path: 'users',
            loadComponent: () => import('./pages/users/users').then((m) => m.UsersPage),
            canActivate: [adminGuard],
          },
          {
            path: 'audit',
            loadComponent: () => import('./pages/audit/audit').then((m) => m.AuditPage),
            canActivate: [adminGuard],
          },
          {
            path: 'parametres-societe',
            loadComponent: () => import('./pages/parametres-societe/parametres-societe').then((m) => m.ParametresSocietePage),
            canActivate: [adminGuard],
          },
          {
            path: 'pcg',
            loadComponent: () => import('./pages/pcg/pcg').then((m) => m.PcgPage),
          },
          {
            path: 'periodes',
            loadComponent: () => import('./pages/periodes/periodes').then((m) => m.PeriodesPage),
          },
          {
            path: 'exercices',
            loadComponent: () => import('./pages/exercices/exercices').then((m) => m.ExercicesPage),
          },
          {
            path: 'comptes',
            loadComponent: () => import('./pages/comptes/comptes').then((m) => m.ComptesPage),
          },
          {
            path: 'axes',
            loadComponent: () => import('./pages/axes/axes').then((m) => m.AxesPage),
          },
          {
            path: 'sections',
            loadComponent: () => import('./pages/sections/sections').then((m) => m.SectionsPage),
          },
        ],
      },
      {
        path: 'profile',
        loadComponent: () => import('./pages/profile/profile').then((m) => m.ProfilePage),
      },
    ],
  },
  // ── SuperAdmin (hors guards tenant) ─────────────────────────────────────────
  {
    path: 'superadmin/login',
    loadComponent: () =>
      import('./pages/superadmin-login/superadmin-login').then((m) => m.SuperAdminLoginPage),
  },
  {
    path: 'superadmin',
    canActivate: [superAdminGuard],
    loadComponent: () =>
      import('./pages/superadmin/superadmin').then((m) => m.SuperAdminPage),
  },
  { path: '**', redirectTo: '/dashboard' },
];
