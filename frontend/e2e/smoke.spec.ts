import { test, expect } from '@playwright/test';
import { connexionParFormulaire, loginAsAdmin } from './helpers';

const ADMIN_EMAIL = 'admin@syscora.com';
const ADMIN_PASSWORD = 'Admin@2024';


test.describe('Syscora E2E smoke', () => {
  test('login admin accède au dashboard', async ({ page }) => {
    await connexionParFormulaire(page);
    await expect(page.locator('body')).toContainText(/dashboard|tableau|Syscora/i);
  });

  test('navigation menu charge la page factures', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/factures');
    await expect(page.locator('h1')).toContainText('Facturation');
  });

  test('routes publiques accessibles sans auth', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByRole('heading', { name: 'Connexion' })).toBeVisible();
    await page.goto('/forgot-password');
    await expect(page.locator('body')).toContainText(/mot de passe|oubli/i);
  });
});
