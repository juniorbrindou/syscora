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

test.describe('Clôture exercice Epic 5', () => {
  test('créer un exercice puis le clôturer via le wizard', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/exercices');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('h1')).toContainText('Exercices comptables');

    // Année aléatoire pour éviter les collisions d'unicité entre exécutions locales
    const annee = 2001 + Math.floor(Math.random() * 20);

    await page.getByRole('button', { name: '+ Créer un exercice' }).click();
    await page.locator('input[type="number"]').fill(String(annee));
    await page.getByRole('button', { name: "Créer l'exercice" }).click();
    await expect(page.locator('.alert-success')).toContainText(`Exercice ${annee} créé`, { timeout: 15_000 });

    const ligne = page.locator('tbody tr', { hasText: String(annee) });
    await expect(ligne).toContainText('Ouvert');

    // Étape 1 — vérification : la simulation s'affiche
    await ligne.getByRole('button', { name: 'Clôturer' }).click();
    await expect(page.locator('.modal h2')).toContainText(`Vérification préalable — Exercice ${annee}`);
    await expect(page.locator('.kpi-value').first()).toBeVisible({ timeout: 15_000 });
    await page.getByRole('button', { name: 'Continuer' }).click();

    // Étape 2 — confirmation par saisie
    await expect(page.locator('.modal h2')).toContainText('Confirmation');
    const boutonLancer = page.getByRole('button', { name: 'Lancer la clôture' });
    await expect(boutonLancer).toBeDisabled();
    await page.locator('.modal input.form-control').fill(`CLÔTURER ${annee}`);
    await expect(boutonLancer).toBeEnabled();
    await boutonLancer.click();

    // Étape 3 — résultat
    await expect(page.locator('.modal')).toContainText(`Exercice ${annee} clos avec succès`, { timeout: 30_000 });
    await page.getByRole('button', { name: 'Fermer' }).click();

    await page.waitForLoadState('networkidle');
    await expect(page.locator('tbody tr', { hasText: String(annee) })).toContainText('Clos');
  });
});
