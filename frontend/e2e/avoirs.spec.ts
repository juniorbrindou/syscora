import { test, expect } from '@playwright/test';
import { loginAsAdmin } from './helpers';
import { factureEmise } from './fixtures';


test.describe('Avoirs Epic 5', () => {
  test('créer un avoir depuis une facture émise, émettre et télécharger le PDF', async ({ page }) => {
    await loginAsAdmin(page);
    const { numero } = await factureEmise(page, 0);
    await page.goto('/factures');
    await page.waitForLoadState('networkidle');

    // Facture émise créée par l'API pour ce test
    const ligneFacture = page.locator('tbody tr', { hasText: numero });
    await expect(ligneFacture).toBeVisible({ timeout: 15_000 });
    await ligneFacture.getByRole('button', { name: 'Créer un avoir' }).click();

    // Modale : motif requis, lignes pré-remplies depuis la facture
    await expect(page.locator('.modal')).toContainText(`Créer un avoir — Facture ${numero}`);
    await expect(page.locator('.modal tbody tr').first()).toBeVisible();
    await page.locator('.modal input[placeholder*="remise"]').fill('Remise E2E Playwright');

    // Quantité ajustable
    const qte = page.locator('.modal input.qte').first();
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
