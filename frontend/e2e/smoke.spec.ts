import { test, expect } from '@playwright/test';

const ADMIN_EMAIL = 'admin@syscora.com';
const ADMIN_PASSWORD = 'Admin@2024';

async function loginAsAdmin(page: import('@playwright/test').Page) {
  await page.goto('/login');
  await page.locator('#email').fill(ADMIN_EMAIL);
  await page.locator('#password').fill(ADMIN_PASSWORD);
  await page.getByRole('button', { name: 'Se connecter' }).click();
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 30_000 });
}

test.describe('Syscora E2E smoke', () => {
  test('login admin accède au dashboard', async ({ page }) => {
    await loginAsAdmin(page);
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
