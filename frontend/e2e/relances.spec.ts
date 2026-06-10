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

test.describe('Relances clients Epic 5', () => {
  test('relancer une facture en retard et consulter l’historique', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/relances');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('h1')).toContainText('Relances clients');

    // La facture de démo en retard apparaît
    const ligne = page.locator('tbody tr', { hasText: 'VT-DEMO-EPIC5-001' });
    await expect(ligne).toBeVisible({ timeout: 15_000 });
    await expect(ligne.locator('.retard')).toBeVisible();

    // Modale : template niveau 1 pré-chargé
    await ligne.getByRole('button', { name: 'Relancer' }).click();
    await expect(page.locator('.modal h2')).toContainText('Relancer — VT-DEMO-EPIC5-001');
    await expect(page.locator('.modal')).toContainText('Niveau de relance');
    const champObjet = page.locator('.modal .form-group', { hasText: 'Objet' }).locator('input');
    await expect(champObjet).toHaveValue(/Rappel amiable/, { timeout: 10_000 });

    // Modifier l'email destinataire puis envoyer
    const champEmail = page.locator('.modal input[type="email"]');
    await champEmail.fill('relance.e2e@example.com');
    await page.getByRole('button', { name: 'Envoyer' }).click();

    // SMTP factice en E2E : la relance est créée et tracée (toast affiché)
    await expect(page.locator('.alert-success')).toContainText('Relance', { timeout: 20_000 });

    // Historique : la relance apparaît avec son objet
    await page.getByRole('button', { name: 'Historique relances' }).click();
    await page.waitForLoadState('networkidle');
    await expect(page.locator('tbody tr', { hasText: 'Rappel amiable' }).first()).toBeVisible({ timeout: 15_000 });
  });
});
