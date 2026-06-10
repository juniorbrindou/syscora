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

test.describe('Rapports analytiques Epic 5', () => {
  test('P&L, balance et export', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/rapports-analytiques');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('h1')).toContainText('Rapports analytiques');

    // Période 2025 (données de démo Epic 5)
    const dates = page.locator('input[type="date"]');
    await dates.nth(0).fill('2025-01-01');
    await dates.nth(1).fill('2025-12-31');
    await page.getByRole('button', { name: 'Actualiser' }).click();
    await page.waitForLoadState('networkidle');

    // Tableau P&L peuplé + cards de récapitulatif
    await expect(page.locator('tbody tr').first()).toBeVisible({ timeout: 15_000 });
    await expect(page.locator('.kpi', { hasText: 'Résultat net' })).toBeVisible();

    // Onglet balance
    await page.getByRole('button', { name: 'Balance analytique' }).click();
    await page.getByRole('button', { name: 'Actualiser' }).click();
    await page.waitForLoadState('networkidle');
    await expect(page.locator('.equilibre')).toBeVisible({ timeout: 15_000 });

    // Export xlsx → un téléchargement se déclenche
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Exporter' }).click();
    await page.getByRole('button', { name: 'Excel .xlsx' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/^syscora-balance-.*\.xlsx$/);
  });
});
