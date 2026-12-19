import { test, expect } from '@playwright/test';
import { loginAsAdmin } from './helpers';
import { analytique, regleRepartition } from './fixtures';


test.describe('Répartition automatique Epic 4', () => {
  test('simuler et exécuter une règle demo 70/30', async ({ page }) => {
    await loginAsAdmin(page);
    const d = await analytique(page, new Date().getFullYear());
    const libelle = `Frais généraux ${d.ref} 70-30`;
    await regleRepartition(page, libelle, d.axeA.id, d.axeB.id, d.compte.code);
    await page.goto('/regles-repartition');
    await expect(page.locator('h1')).toContainText('Règles de répartition automatique');

    const ligneRegle = page.locator('tbody tr', { hasText: libelle });
    await expect(ligneRegle).toBeVisible({ timeout: 15_000 });

    await ligneRegle.getByRole('button', { name: 'Simuler' }).click();
    await expect(page.locator('h2')).toContainText('Simuler');
    await page.getByRole('button', { name: 'Lancer simulation' }).click();

    await expect(page.locator('.stats')).toContainText('traitée', { timeout: 15_000 });
    const previewRows = page.locator('table.table--compact tbody tr');
    await expect(previewRows.first()).toBeVisible();
    expect(await previewRows.count()).toBeGreaterThanOrEqual(1);

    await page.evaluate(() => { window.confirm = () => true; });
    await page.getByRole('button', { name: 'Confirmer exécution' }).click();
    await expect(page.locator('.alert-success')).toContainText('Exécution', { timeout: 15_000 });

    await ligneRegle.getByRole('button', { name: 'Historique' }).click();
    await expect(page.locator('h2')).toContainText('Historique');
    await expect(page.locator('table.table--compact tbody tr').first()).toBeVisible({ timeout: 10_000 });
  });
});
