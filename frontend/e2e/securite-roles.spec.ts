import { test, expect } from '@playwright/test';
import { api, invaliderSession, loginAsAdmin } from './helpers';

test.describe('Sécurité et accès', () => {
  test('une page protégée redirige vers la connexion sans session', async ({ page }) => {
    await page.goto('/factures');
    await expect(page).toHaveURL(/\/login/);
  });

  test('mauvais mot de passe : message d\'erreur, pas de session', async ({ page }) => {
    await page.goto('/login');
    await page.locator('#email').fill('admin@syscora.com');
    await page.locator('#password').fill('Mauvais-mot-de-passe-1!');
    await page.getByRole('button', { name: 'Se connecter' }).click();
    await expect(page).toHaveURL(/\/login/);
    await expect(page.locator('.alert-danger, .error, [role="alert"]').first()).toBeVisible({ timeout: 10_000 });
  });

  test('l\'API refuse une écriture négative avec un message exploitable', async ({ page }) => {
    await loginAsAdmin(page);
    const comptes = (await (await api(page, 'get', '/pcg/comptes?limit=2')).json()).data as { id: number }[];
    const journaux = (await (await api(page, 'get', '/journaux')).json()).data as { id: number }[];
    const r = await api(page, 'post', '/grand-livre', {
      date_ecriture: new Date().toISOString(), libelle: 'Négative', journal_id: journaux[0].id,
      lignes: [{ compte_id: comptes[0].id, debit: -5, credit: 0 }, { compte_id: comptes[1].id, debit: 0, credit: -5 }],
    });
    expect(r.status()).toBe(422);
    expect((await r.json()).message).toContain('négatifs');
  });

  test('déconnexion : la session ne permet plus d\'appeler l\'API', async ({ page }) => {
    await loginAsAdmin(page);
    expect((await api(page, 'get', '/factures')).status()).toBe(200);
    await api(page, 'post', '/auth/logout');
    invaliderSession();
    await page.context().clearCookies();
    expect((await api(page, 'get', '/factures')).status()).toBe(401);
  });
});
