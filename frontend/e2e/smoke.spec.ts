import { test, expect } from '@playwright/test';
import { connexionParFormulaire, loginAsAdmin } from './helpers';


test.describe('Syscora E2E smoke', () => {
  test('login admin accède au dashboard', async ({ page }) => {
    test.setTimeout(150_000);   // peut attendre la fin de la fenêtre du limiteur (5 connexions / 60 s)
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
