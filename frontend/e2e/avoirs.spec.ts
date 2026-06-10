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

test.describe('Avoirs Epic 5', () => {
  test('créer un avoir depuis une facture émise, émettre et télécharger le PDF', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/factures');
    await page.waitForLoadState('networkidle');

    // Facture EMISE des données de démo Epic 5
    const ligneFacture = page.locator('tbody tr', { hasText: 'VT-DEMO-EPIC5-001' });
    await expect(ligneFacture).toBeVisible({ timeout: 15_000 });
    await ligneFacture.getByRole('button', { name: 'Créer un avoir' }).click();

    // Modale : motif requis, lignes pré-remplies depuis la facture
    await expect(page.locator('.modal--avoir')).toContainText('Créer un avoir — Facture VT-DEMO-EPIC5-001');
    await expect(page.locator('.modal--avoir tbody tr').first()).toBeVisible();
    await page.locator('.modal--avoir input[placeholder*="remise"]').fill('Remise E2E Playwright');

    // Quantité ajustable
    const qte = page.locator('.modal--avoir input.qte').first();
    await qte.fill('1');

    await page.getByRole('button', { name: 'Enregistrer et émettre' }).click();
    await expect(page.locator('.page-alert')).toContainText('émis', { timeout: 20_000 });

    // L'avoir EMIS apparaît sur /avoirs
    await page.goto('/avoirs');
    await page.waitForLoadState('networkidle');
    const ligneAvoir = page.locator('tbody tr', { hasText: 'EMIS' }).first();
    await expect(ligneAvoir).toBeVisible({ timeout: 15_000 });

    // Téléchargement du PDF
    const downloadPromise = page.waitForEvent('download');
    await ligneAvoir.getByRole('button', { name: 'PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/^AV-.*\.pdf$/);
  });
});
