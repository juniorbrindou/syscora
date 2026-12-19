import { test, expect, Page } from '@playwright/test';
import { api, loginAsAdmin } from './helpers';
import { unique } from './fixtures';

async function compte(page: Page, prefixe: string) {
  const r = await (await api(page, 'get', `/pcg/comptes?limit=100&search=${prefixe}`)).json();
  return (r.data as any[]).find(c => c.numero.startsWith(prefixe));
}

/** Une charge de 1 234 000 (perte) : le résultat doit figurer au passif, en négatif, sans chevauchement de colonnes. */
async function perte(page: Page, annee: number) {
  const journaux = (await (await api(page, 'get', '/journaux')).json()).data as { id: number }[];
  const charge = await compte(page, '6');
  const banque = await compte(page, '5');
  const r = await api(page, 'post', '/grand-livre', {
    date_ecriture: `${annee}-03-10T00:00:00Z`, libelle: `Perte E2E ${unique()}`, journal_id: journaux[0].id,
    lignes: [{ compte_id: charge.id, debit: 1234000, credit: 0 }, { compte_id: banque.id, debit: 0, credit: 1234000 }],
  });
  expect(r.status()).toBe(201);
}

async function genere(page: Page, onglet: string, annee: number) {
  await page.goto('/rapports');
  await page.locator('input.year-input').first().fill(String(annee));
  await page.getByRole('button', { name: onglet }).click();
  await page.locator('.btn-generate').click();
  await expect(page.locator('.resultat-columns')).toBeVisible({ timeout: 15_000 });
}

/** Aucune cellule de montant ne dépasse de sa colonne : celles de gauche ne recouvrent pas la colonne de droite. */
async function sansChevauchement(page: Page) {
  const cols = page.locator('.resultat-col');
  const [gauche, droite] = [await cols.nth(0).boundingBox(), await cols.nth(1).boundingBox()];
  expect(gauche && droite).toBeTruthy();
  const montants = cols.nth(0).locator('td.cell-amount');
  for (let i = 0; i < await montants.count(); i++) {
    const b = (await montants.nth(i).boundingBox())!;
    expect(b.x + b.width).toBeLessThanOrEqual(gauche!.x + gauche!.width + 1);
  }
  const droiteMontants = cols.nth(1).locator('td.cell-amount');
  for (let i = 0; i < await droiteMontants.count(); i++) {
    const b = (await droiteMontants.nth(i).boundingBox())!;
    expect(b.x).toBeGreaterThanOrEqual(droite!.x - 1);
  }
}

test.describe('Bilan et compte de résultat — affichage', () => {
  test('colonnes lisibles et perte au passif (bureau)', async ({ page }) => {
    await loginAsAdmin(page);
    await perte(page, 2031);

    await genere(page, 'Compte de résultat', 2031);
    await expect(page.locator('.resultat-col').nth(0).locator('td.cell-amount').first()).toBeVisible();
    await sansChevauchement(page);

    await genere(page, 'Bilan', 2031);
    await sansChevauchement(page);
    const actif = page.locator('.resultat-col').nth(0);
    const passif = page.locator('.resultat-col').nth(1);
    await expect(actif).not.toContainText('Résultat de l\'exercice');
    await expect(passif).toContainText('Résultat de l\'exercice (perte)');
    await expect(passif.locator('tr', { hasText: 'perte' }).locator('td.cell-amount')).toContainText('1');
  });

  test('375 px : pas de défilement horizontal de la page', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await loginAsAdmin(page);
    await perte(page, 2032);
    await genere(page, 'Bilan', 2032);
    const deborde = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(deborde).toBe(false);
  });
});
