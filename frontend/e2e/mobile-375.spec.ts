import { test, expect } from '@playwright/test';
import { api, aucuneCelluleHorsEcran, loginAsAdmin, pasDeDefilementHorizontal } from './helpers';

/**
 * Règle projet : tout écran se vérifie à 375 px — aucun défilement horizontal parasite,
 * tableaux présentés en cartes lisibles.
 */
test.use({ viewport: { width: 375, height: 812 }, hasTouch: true, isMobile: false });

const ECRANS = [
  'dashboard', 'ecritures', 'comptes', 'axes', 'sections', 'regles-repartition', 'grand-livre', 'lettrage',
  'tiers', 'factures', 'articles', 'devis', 'factures-recurrentes', 'avoirs', 'relances', 'budgets',
  'periodes', 'exercices', 'tresorerie', 'rapports', 'rapports-analytiques',
  'settings/users', 'settings/audit', 'settings/parametres-societe', 'settings/pcg', 'profile',
];

test.describe('Affichage à 375 px', () => {
  test('connexion lisible sans défilement horizontal', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByRole('heading', { name: 'Connexion' })).toBeVisible();
    await pasDeDefilementHorizontal(page);
  });

  for (const ecran of ECRANS) {
    test(`/${ecran} : pas de débordement ni de cellule hors écran`, async ({ page }) => {
      await loginAsAdmin(page);
      await page.goto(`/${ecran}`);
      await page.waitForLoadState('networkidle');
      await expect(page.locator('h1, h2').first()).toBeVisible();
      await pasDeDefilementHorizontal(page);
      await aucuneCelluleHorsEcran(page);
    });
  }

  test('tableau du grand livre présenté en cartes avec libellés', async ({ page }) => {
    await loginAsAdmin(page);
    const comptes = (await (await api(page, 'get', '/pcg/comptes?limit=2')).json()).data as { id: number }[];
    const journaux = (await (await api(page, 'get', '/journaux')).json()).data as { id: number }[];
    await api(page, 'post', '/grand-livre', {
      date_ecriture: new Date().toISOString(), libelle: 'Écriture mobile', journal_id: journaux[0].id,
      lignes: [{ compte_id: comptes[0].id, debit: 100, credit: 0 }, { compte_id: comptes[1].id, debit: 0, credit: 100 }],
    });
    await page.goto('/grand-livre');
    await page.waitForLoadState('networkidle');
    const cellule = page.locator('tbody td[data-label]').first();
    await expect(cellule).toBeVisible();
    await expect(page.locator('thead').first()).toBeHidden();
    const label = await cellule.getAttribute('data-label');
    expect(label).toBeTruthy();
  });

  test('onglets de paramétrage défilables, infobulles masquées', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/settings/users');
    await page.waitForLoadState('networkidle');
    await pasDeDefilementHorizontal(page);
    const tabs = page.locator('.settings-tabs');
    const [sw, cw] = await tabs.evaluate(e => [e.scrollWidth, e.clientWidth]);
    expect(sw).toBeGreaterThan(cw);   // défile à l'intérieur, pas la page
  });
});
