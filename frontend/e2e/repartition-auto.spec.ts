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

test.describe('Répartition automatique Epic 4', () => {
  test('simuler et exécuter une règle demo 70/30', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/regles-repartition');
    await expect(page.locator('h1')).toContainText('Règles de répartition automatique');

    await expect(page.locator('tbody tr').first()).toContainText('Frais généraux IT/MKT 70-30', { timeout: 15_000 });

    await page.getByRole('button', { name: 'Simuler' }).first().click();
    await expect(page.locator('h2')).toContainText('Simuler');
    await page.getByRole('button', { name: 'Lancer simulation' }).click();

    await expect(page.locator('.stats')).toContainText('traitée', { timeout: 15_000 });
    const previewRows = page.locator('table.table--compact tbody tr');
    await expect(previewRows.first()).toBeVisible();
    expect(await previewRows.count()).toBeGreaterThanOrEqual(1);

    await page.evaluate(() => { window.confirm = () => true; });
    await page.getByRole('button', { name: 'Confirmer exécution' }).click();
    await expect(page.locator('.alert-success')).toContainText('Exécution', { timeout: 15_000 });

    await page.getByRole('button', { name: 'Historique' }).first().click();
    await expect(page.locator('h2')).toContainText('Historique');
    await expect(page.locator('table.table--compact tbody tr').first()).toBeVisible({ timeout: 10_000 });
  });
});
