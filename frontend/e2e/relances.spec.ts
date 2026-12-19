import { test, expect } from '@playwright/test';
import { loginAsAdmin } from './helpers';
import { factureEmise } from './fixtures';


test.describe('Relances clients Epic 5', () => {
  test('relancer une facture en retard et consulter l’historique', async ({ page }) => {
    await loginAsAdmin(page);
    const { numero } = await factureEmise(page, 60);
    await page.goto('/relances');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('h1')).toContainText('Relances clients');

    // La facture en retard créée pour ce test apparaît
    const ligne = page.locator('tbody tr', { hasText: numero });
    await expect(ligne).toBeVisible({ timeout: 15_000 });
    await expect(ligne.locator('.retard')).toBeVisible();

    // Modale : template niveau 1 pré-chargé
    await ligne.getByRole('button', { name: 'Relancer' }).click();
    await expect(page.locator('.modal h2')).toContainText(`Relancer — ${numero}`);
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
