import { test, expect, Page } from '@playwright/test';
import { api, loginAsAdmin, pasDeDefilementHorizontal } from './helpers';
import { analytique, regleRepartition, unique } from './fixtures';

async function compte(page: Page, prefixe: string) {
  const r = await (await api(page, 'get', `/pcg/comptes?limit=100&search=${prefixe}`)).json();
  return (r.data as any[]).find(c => c.numero.startsWith(prefixe));
}

/** L'élément est entièrement visible dans la fenêtre ET reçoit le clic (rien ne le recouvre). */
async function cliquable(page: Page, selecteur: string) {
  const el = page.locator(selecteur).first();
  await expect(el).toBeVisible();
  const ok = await el.evaluate((n: Element) => {
    const r = n.getBoundingClientRect();
    const haut = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return r.top >= 0 && r.bottom <= window.innerHeight && (haut === n || n.contains(haut));
  });
  expect(ok).toBe(true);
}

test.describe('Retours du 19 déc.', () => {
  test('1 · trésorerie : la liste des comptes GL de classe 5 est remplie', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/tresorerie');
    await page.getByRole('button', { name: '+ Compte bancaire' }).click();
    const options = page.locator('select[formControlName="compte_gl_id"] option');
    await expect.poll(async () => options.count(), { timeout: 15_000 }).toBeGreaterThan(1);
  });

  for (const [nom, largeur] of [['bureau', 1280], ['375 px', 375]] as const) {
    test(`3 · écritures analytiques : la fenêtre Répartir est utilisable (${nom})`, async ({ page }) => {
      await page.setViewportSize({ width: largeur, height: 800 });
      await loginAsAdmin(page);
      await analytique(page, new Date().getFullYear(), 2);
      await page.goto('/ecritures');
      await page.getByRole('button', { name: 'Répartir' }).first().click();
      await expect(page.locator('.modal-card')).toBeVisible();
      await cliquable(page, '.modal-card .btn-primary');
      await cliquable(page, '.modal-card .btn-secondary:has-text("Annuler")');
      await pasDeDefilementHorizontal(page);
    });
  }

  test('5 · tableau de bord : le sélecteur d\'année reste affiché en vue Année', async ({ page }) => {
    await loginAsAdmin(page);
    const journaux = (await (await api(page, 'get', '/journaux')).json()).data as { id: number }[];
    const [charge, banque] = [await compte(page, '6'), await compte(page, '5')];
    expect((await api(page, 'post', '/grand-livre', {
      date_ecriture: `${new Date().getFullYear()}-02-10T00:00:00Z`, libelle: `Charge e2e ${unique()}`, journal_id: journaux[0].id,
      lignes: [{ compte_id: charge.id, debit: 5000, credit: 0 }, { compte_id: banque.id, debit: 0, credit: 5000 }],
    })).status()).toBe(201);
    await page.goto('/dashboard');
    await page.getByRole('button', { name: 'Année', exact: true }).click();
    const select = page.locator('.year-select');
    await expect(select).toBeVisible();
    await expect(select).toBeDisabled();
    await page.getByRole('button', { name: 'Mois', exact: true }).click();
    await expect(select).toBeEnabled();
  });

  test('8 · factures : un brouillon se modifie, se télécharge et se supprime', async ({ page }) => {
    await loginAsAdmin(page);
    const ref = unique();
    const tiers = (await (await api(page, 'post', '/tiers', { code: `B${ref}`.slice(0, 20), raison_sociale: `Client ${ref}`, type: 'CLIENT', code_pays: 'CI' })).json()).data;
    const tvas = (await (await api(page, 'get', '/pcg/tva')).json()).data as { id: number }[];
    const f = (await (await api(page, 'post', '/factures', {
      tiers_id: tiers.id, type: 'VENTE', date_facture: '2030-01-05',
      lignes: [{ designation: 'Brouillon e2e', quantite: 1, prix_unitaire_ht: 1000, taux_tva_id: tvas[0].id }],
    })).json()).data;

    await page.goto('/factures');
    const ligne = page.locator('tr', { hasText: f.numero });
    await expect(ligne).toBeVisible({ timeout: 15_000 });
    const pdf = page.waitForResponse(r => r.url().includes(`/factures/${f.id}/pdf`));
    await ligne.getByRole('button', { name: 'PDF' }).click();
    expect((await pdf).status()).toBe(200);

    await ligne.getByRole('button', { name: 'Modifier' }).click();
    await expect(page.getByRole('heading', { name: `Modifier le brouillon ${f.numero}` })).toBeVisible();
    await page.getByRole('button', { name: 'Annuler' }).last().click().catch(() => {});

    page.once('dialog', d => d.accept());
    await page.reload();
    const ligne2 = page.locator('tr', { hasText: f.numero });
    await ligne2.getByRole('button', { name: 'Supprimer' }).click();
    await expect(page.locator('tr', { hasText: f.numero })).toHaveCount(0, { timeout: 15_000 });
  });

  test('10 · paramètres société : Enregistrer reste actif sans identifiants légaux', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/settings/parametres-societe');
    const champ = page.locator('input[maxlength="14"], input[maxlength="30"]').first();
    await expect(champ).toBeVisible({ timeout: 15_000 });
    await champ.fill('');
    await expect(page.getByRole('button', { name: 'Enregistrer' })).toBeEnabled();
  });

  test('11 · règles de répartition : la fenêtre Simuler a un bouton Fermer', async ({ page }) => {
    await loginAsAdmin(page);
    const a = await analytique(page, new Date().getFullYear(), 1);
    await regleRepartition(page, `Règle ${a.ref}`, a.axeA.id, a.axeB.id, '999');
    await page.goto('/regles-repartition');
    await page.locator('tr', { hasText: `Règle ${a.ref}` }).getByRole('button', { name: 'Simuler' }).click();
    await page.getByRole('button', { name: 'Lancer simulation' }).click();
    await expect(page.locator('.alert-warn')).toContainText('999');
    await page.locator('.modal-actions').getByRole('button', { name: 'Fermer' }).click();
    await expect(page.locator('.modal')).toHaveCount(0);
  });
});
