import { test, expect, Page } from '@playwright/test';

const BASE = process.env['BASE_URL'] ?? 'http://localhost:4200';

async function loginAsAdmin(page: Page) {
  await page.goto(`${BASE}/login`);
  await page.locator('#email').fill('admin@syscora.com');
  await page.locator('#password').fill('Admin@2024');
  await page.getByRole('button', { name: 'Se connecter' }).click();
  await expect(page).toHaveURL(/dashboard/, { timeout: 30_000 });
}

test.describe('Epic 7 — Catalogue articles', () => {
  test.describe.configure({ mode: 'serial' });

  const CODE = `E2E-ART-${Date.now() % 100000}`;

  test('créer un article et le retrouver dans la liste', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/articles`);
    await expect(page.locator('h1')).toContainText('Catalogue articles', { timeout: 15_000 });

    await page.getByRole('button', { name: '+ Nouvel article' }).click();
    await page.locator('input[formcontrolname="code"]').fill(CODE);
    await page.locator('input[formcontrolname="designation"]').fill('Prestation E2E');
    await page.locator('input[formcontrolname="prix_unitaire_ht"]').fill('420');
    await page.locator('select[formcontrolname="taux_tva_id"]').selectOption({ index: 0 });
    await page.getByRole('button', { name: 'Créer' }).click();

    await expect(page.locator('.alert-success')).toContainText('créé', { timeout: 15_000 });
    await page.locator('.filters-bar input').fill(CODE);
    await expect(page.locator('table tbody tr')).toHaveCount(1, { timeout: 15_000 });
  });

  test('modifier le prix de l’article', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/articles`);
    await page.locator('.filters-bar input').fill(CODE);
    await page.waitForLoadState('networkidle');

    await page.locator('table tbody tr').first().getByTitle('Modifier').click();
    await page.locator('input[formcontrolname="prix_unitaire_ht"]').fill('480');
    await page.getByRole('button', { name: 'Mettre à jour' }).click();

    await expect(page.locator('.alert-success')).toContainText('mis à jour', { timeout: 15_000 });
    await expect(page.locator('table tbody tr').first()).toContainText('480');
  });
});

test.describe('Epic 7 — Factures récurrentes', () => {
  test.describe.configure({ mode: 'serial' });

  test('créer un modèle mensuel', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/factures-recurrentes`);
    await expect(page.locator('h1')).toContainText('Factures récurrentes', { timeout: 15_000 });

    await page.getByRole('button', { name: '+ Nouveau modèle' }).click();
    await page.locator('.modal input').first().fill('Abonnement E2E');

    await page.locator('.modal app-searchable-select').first().click();
    await page.locator('.option, [role="option"]').first().click();

    await page.locator('.modal .lignes-table input[type="text"]').first().fill('Forfait mensuel');
    const nums = page.locator('.modal .lignes-table input[type="number"]');
    await nums.nth(1).fill('99');

    await page.getByRole('button', { name: 'Créer le modèle' }).click();
    await expect(page.locator('.alert-success')).toContainText('créé', { timeout: 15_000 });
    await expect(page.locator('table tbody tr', { hasText: 'Abonnement E2E' })).toBeVisible();
  });

  test('générer une facture manuellement', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/factures-recurrentes`);
    await page.waitForLoadState('networkidle');

    page.on('dialog', (dialog) => dialog.accept());
    const ligne = page.locator('table tbody tr', { hasText: 'Abonnement E2E' }).first();
    await ligne.getByRole('button', { name: 'Générer maintenant' }).click();

    await expect(page.locator('.alert-success')).toContainText('générée', { timeout: 15_000 });
    await expect(ligne.locator('td').nth(4)).not.toContainText('0');
  });

  test('mettre le modèle en pause', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/factures-recurrentes`);
    await page.waitForLoadState('networkidle');

    page.on('dialog', (dialog) => dialog.accept());
    const ligne = page.locator('table tbody tr', { hasText: 'Abonnement E2E' }).first();
    await ligne.getByRole('button', { name: 'Pause' }).click();

    await expect(page.locator('.alert-success')).toContainText('pause', { timeout: 15_000 });
    await expect(ligne.locator('.badge--paused')).toBeVisible();
  });
});
