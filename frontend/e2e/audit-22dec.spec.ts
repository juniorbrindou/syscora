import { test, expect } from '@playwright/test';
import { loginAsAdmin } from './helpers';

test.describe('Audit du 22 déc.', () => {
  for (const chemin of ['/forgot-password', '/reset-password?token=faux', '/verify-email?token=faux']) {
    test(`B7 · ${chemin.split('?')[0]} reste affichée sans session`, async ({ page }) => {
      await page.goto(chemin);
      await page.waitForTimeout(2500);
      expect(new URL(page.url()).pathname).toBe(chemin.split('?')[0]);
    });
  }

  test('tableau de bord : aucun montant tronqué à 1440 px et 375 px', async ({ page }) => {
    await loginAsAdmin(page);
    for (const width of [1440, 375]) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto('/dashboard');
      await expect(page.locator('.kpi-value').first()).toBeVisible({ timeout: 15_000 });
      const tronques = await page.locator('.kpi-value').evaluateAll(els => els.filter(e => e.scrollWidth > e.clientWidth + 1).length);
      expect(tronques).toBe(0);
    }
  });
});
