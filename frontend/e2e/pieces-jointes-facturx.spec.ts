import { test, expect, Page } from '@playwright/test';
import { loginAsAdmin } from './helpers';
import { factureEmise } from './fixtures';

const BASE = process.env['BASE_URL'] ?? 'http://127.0.0.1:8502';

const PDF_MINIMAL = Buffer.from('%PDF-1.4 contenu de test e2e');


test.describe('Epic 7 — Pièces jointes', () => {
  test.describe.configure({ mode: 'serial' });

  test('attacher un PDF à une facture puis le retrouver', async ({ page }) => {
    await loginAsAdmin(page);
    const { numero } = await factureEmise(page, 0);
    await page.goto(`${BASE}/factures`);
    await page.waitForLoadState('networkidle');

    await page.locator('table tbody tr', { hasText: numero }).getByTitle('Pièces jointes').click();
    await expect(page.getByRole('heading', { name: `Pièces jointes — ${numero}` })).toBeVisible({ timeout: 15_000 });

    const fileInput = page.locator('app-pieces-jointes-modal input[type="file"]');
    await fileInput.setInputFiles({
      name: 'justificatif-e2e.pdf',
      mimeType: 'application/pdf',
      buffer: PDF_MINIMAL,
    });

    await expect(page.locator('.pj-item', { hasText: 'justificatif-e2e.pdf' })).toBeVisible({ timeout: 15_000 });
  });

  test('un fichier interdit est refusé avec un message français', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/factures`);
    await page.waitForLoadState('networkidle');

    await page.locator('table tbody tr').first().getByTitle('Pièces jointes').click();
    const fileInput = page.locator('app-pieces-jointes-modal input[type="file"]');
    await fileInput.setInputFiles({
      name: 'script.exe',
      mimeType: 'application/octet-stream',
      buffer: Buffer.from('MZ\x90\x00'),
    });

    await expect(page.locator('.pj-error')).toContainText('non autorisé', { timeout: 15_000 });
  });

  test('retélécharger la pièce jointe', async ({ page }) => {
    await loginAsAdmin(page);
    const { numero } = await factureEmise(page, 0);
    await page.goto(`${BASE}/factures`);
    await page.waitForLoadState('networkidle');

    await page.locator('table tbody tr', { hasText: numero }).getByTitle('Pièces jointes').click();
    await page.locator('app-pieces-jointes-modal input[type="file"]').setInputFiles({
      name: 'justificatif-e2e.pdf', mimeType: 'application/pdf', buffer: PDF_MINIMAL,
    });
    const item = page.locator('.pj-item', { hasText: 'justificatif-e2e.pdf' });
    await expect(item).toBeVisible({ timeout: 15_000 });

    const downloadPromise = page.waitForEvent('download', { timeout: 20_000 });
    await item.getByTitle('Télécharger').click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('justificatif-e2e.pdf');
  });
});

test.describe('Epic 7 — Factur-X', () => {
  test('facture émise : le bouton Factur-X répond (téléchargement ou modale champs manquants)', async ({ page }) => {
    await loginAsAdmin(page);
    await factureEmise(page, 0);
    await page.goto(`${BASE}/factures`);
    await page.waitForLoadState('networkidle');

    const bouton = page.locator('table tbody tr', { hasText: 'EMISE' })
      .first()
      .getByRole('button', { name: 'Factur-X' });

    if (await bouton.count() === 0) {
      test.skip(true, 'Aucune facture de vente émise disponible');
      return;
    }

    const downloadPromise = page.waitForEvent('download', { timeout: 20_000 }).catch(() => null);
    await bouton.click();
    const download = await downloadPromise;

    if (download) {
      expect(download.suggestedFilename()).toMatch(/^facturx-.*\.pdf$/);
    } else {
      // tiers incomplet : la modale liste les champs légaux manquants
      await expect(page.locator('.modal--facturx')).toBeVisible({ timeout: 15_000 });
      await expect(page.locator('.facturx-list li').first()).toBeVisible();
    }
  });

  test('aucun bouton Factur-X sur un brouillon', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/factures`);
    await page.waitForLoadState('networkidle');

    const brouillon = page.locator('table tbody tr', { hasText: 'BROUILLON' }).first();
    if (await brouillon.count() > 0) {
      await expect(brouillon.getByRole('button', { name: 'Factur-X' })).toHaveCount(0);
    }
  });
});
