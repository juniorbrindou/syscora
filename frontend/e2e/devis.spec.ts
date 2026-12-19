import { test, expect, Page } from '@playwright/test';
import { api, loginAsAdmin } from './helpers';
import { article, factureEmise } from './fixtures';

const BASE = process.env['BASE_URL'] ?? 'http://127.0.0.1:8502';


test.describe('Epic 7 — Devis : cycle de vente complet', () => {
  test.describe.configure({ mode: 'serial' });

  test('créer un devis avec un article du catalogue', async ({ page }) => {
    await loginAsAdmin(page);
    await factureEmise(page, 0);   // crée un client sélectionnable
    const art = await article(page);
    await page.goto(`${BASE}/devis`);
    await expect(page.locator('h1')).toContainText('Devis', { timeout: 15_000 });

    await page.getByRole('button', { name: '+ Nouveau devis' }).click();

    // sélection du client
    await page.locator('app-searchable-select').first().click();
    await page.locator('.option, [role="option"]').first().click();

    // sélection d'un article sur la première ligne (si catalogue présent)
    const articleSelect = page.locator('.lignes-table app-searchable-select').first();
    if (await articleSelect.isVisible()) {
      await articleSelect.click();
      const option = page.locator('.option, [role="option"]').filter({ hasText: art.code }).first();
      await expect(option).toBeVisible({ timeout: 10_000 });
      await option.click();
      // la désignation et le prix sont préremplis
      const designation = page.locator('.lignes-table input[type="text"]').first();
      await expect(designation).not.toHaveValue('');
    }

    await page.getByRole('button', { name: /Créer le devis/ }).click();
    await expect(page.locator('.alert-success')).toContainText('Devis créé', { timeout: 15_000 });
    await expect(page.locator('table tbody tr').first()).toContainText('DEV-');
  });

  test('workflow envoyer → accepter → convertir en facture', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/devis`);
    await page.waitForLoadState('networkidle');

    const ligne = page.locator('table tbody tr').first();

    await ligne.getByRole('button', { name: 'Envoyer' }).click();
    await expect(page.locator('.alert-success')).toContainText('envoyé', { timeout: 15_000 });
    await expect(ligne.locator('.badge--envoye')).toBeVisible();

    await ligne.getByRole('button', { name: 'Accepter' }).click();
    await expect(page.locator('.alert-success')).toContainText('accepté', { timeout: 15_000 });
    await expect(ligne.locator('.badge--accepte')).toBeVisible();

    page.on('dialog', (dialog) => dialog.accept());
    await ligne.getByRole('button', { name: '→ Facture' }).click();
    await expect(page.locator('.alert-success')).toContainText('facture', { timeout: 15_000 });
    await expect(ligne.locator('.badge--converti')).toBeVisible();
  });

  test('un devis converti ne propose plus de modification', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/devis`);
    await page.waitForLoadState('networkidle');

    const ligne = page.locator('table tbody tr').first();
    await expect(ligne.getByRole('button', { name: 'Envoyer' })).toHaveCount(0);
    await expect(ligne.getByRole('button', { name: 'Modifier' })).toHaveCount(0);
  });

  test('téléchargement du PDF devis', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/devis`);
    await page.waitForLoadState('networkidle');

    const downloadPromise = page.waitForEvent('download', { timeout: 20_000 });
    await page.locator('table tbody tr').first().getByRole('button', { name: 'PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/DEV-.*\.pdf/);
  });

  test('la facture issue de la conversion apparaît dans /factures', async ({ page }) => {
    await loginAsAdmin(page);
    const liste = await (await api(page, 'get', '/factures?limit=100')).json();
    const issue = (liste.data as any[]).find(f => (f.reference_externe ?? '').startsWith('DEV-'));
    expect(issue, 'une facture issue du devis converti').toBeTruthy();

    await page.goto(`${BASE}/factures`);
    await page.waitForLoadState('networkidle');
    await expect(page.locator('table tbody tr', { hasText: issue.numero })).toBeVisible({ timeout: 15_000 });
  });
});
