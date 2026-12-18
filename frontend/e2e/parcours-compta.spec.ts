import { test, expect } from '@playwright/test';
import { loginAsAdmin, api } from './helpers';

/**
 * Parcours comptable complet, de bout en bout (navigateur + API + base) :
 * écriture saisie à l'écran → facture → règlement partiel puis solde → rapports → dashboard.
 * Les montants de référence sont préfixés pour ne pas dépendre des données de démo.
 */
test.describe.configure({ mode: 'serial' });

const REF = `E2E-${Date.now()}`;

test.describe('Parcours comptable complet', () => {
  test('saisie d\'une écriture équilibrée au grand livre via l\'interface', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/grand-livre');
    await page.waitForLoadState('networkidle');

    await page.getByRole('button', { name: '+ Nouvelle écriture' }).click();
    await page.locator('select[formControlName="journal_id"]').selectOption({ index: 1 });
    await page.locator('input[formControlName="libelle"]').fill(`Écriture ${REF}`);

    const choisirCompte = async (index: number, recherche: string) => {
      await page.locator('app-searchable-select .ss-trigger').nth(index).click();
      await page.locator('.ss-search').fill(recherche);
      await page.locator('.ss-option').first().click();
    };
    await choisirCompte(0, '601');
    await page.locator('input[formControlName="debit"]').nth(0).fill('12500');
    await choisirCompte(1, '521');
    await page.locator('input[formControlName="credit"]').nth(1).fill('12500');

    await expect(page.locator('h2.card-title')).toHaveText('Nouvelle écriture comptable');
    await expect(page.locator('input[formControlName="date_ecriture"]')).not.toHaveValue('');
    await expect(page.locator('.equilibre')).toContainText('Équilibré');
    await page.getByRole('button', { name: "Enregistrer l'écriture" }).click();
    await expect(page.locator('.alert-success')).toBeVisible({ timeout: 15_000 });
    await expect(page.locator('tbody')).toContainText(`Écriture ${REF}`);
  });

  test('une écriture déséquilibrée ne peut pas être enregistrée', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto('/grand-livre');
    await page.getByRole('button', { name: '+ Nouvelle écriture' }).click();
    await page.locator('input[formControlName="libelle"]').fill('Déséquilibrée');
    await page.locator('input[formControlName="debit"]').nth(0).fill('1000');
    await page.locator('input[formControlName="credit"]').nth(1).fill('900');
    await expect(page.locator('.equilibre')).toContainText('Non équilibré');
    await expect(page.getByRole('button', { name: "Enregistrer l'écriture" })).toBeDisabled();
  });

  test('facture émise, règlement partiel puis solde, vus dans l\'interface', async ({ page }) => {
    await loginAsAdmin(page);

    // préparation par l'API : tiers, banque, facture émise (2 × 50 000 HT, TVA 18 %)
    const tvas = (await (await api(page, 'get', '/pcg/tva')).json()).data as { id: number; taux: number }[];
    const tva = tvas.reduce((a, b) => (b.taux > a.taux ? b : a));
    const comptes = async (num: string) => {
      const r = await (await api(page, 'get', `/pcg/comptes?limit=100&search=${num}`)).json();
      return (r.data as any[]).find(c => c.numero.startsWith(num));
    };
    const c411 = await comptes('411');
    const c521 = (await comptes('521')) ?? (await comptes('512'));
    expect(c411 && c521).toBeTruthy();

    const tiers = await (await api(page, 'post', '/tiers', {
      code: REF.slice(-12), raison_sociale: `Client ${REF}`, type: 'CLIENT', code_pays: 'CI', compte_client_id: c411.id,
    })).json();
    expect(tiers.success).toBe(true);
    const banque = await (await api(page, 'post', '/comptes-bancaires', {
      code: `B-${REF.slice(-8)}`, libelle: 'Banque E2E', compte_gl_id: c521.id,
    })).json();

    const f = (await (await api(page, 'post', '/factures', {
      tiers_id: tiers.data.id, type: 'VENTE', date_facture: new Date().toISOString().slice(0, 10),
      lignes: [{ designation: 'Prestation E2E', quantite: 2, prix_unitaire_ht: 50000, taux_tva_id: tva.id }],
    })).json()).data;
    expect((await api(page, 'patch', `/factures/${f.id}/emettre`)).status()).toBe(200);

    const payer = (montant: number) => api(page, 'post', `/factures/${f.id}/paiements`, {
      montant, date_paiement: new Date().toISOString(), mode: 'VIREMENT', compte_bancaire_id: banque.data.id,
    });
    expect((await payer(50000)).status()).toBe(201);
    expect((await payer(70000)).status()).toBe(400);          // dépasse le restant dû
    expect((await payer(68000)).status()).toBe(201);

    // vérification à l'écran
    await page.goto('/factures');
    await page.waitForLoadState('networkidle');
    const ligne = page.locator('tbody tr', { hasText: f.numero });
    await expect(ligne).toBeVisible({ timeout: 15_000 });
    await expect(ligne).toContainText(/PAYEE|Payée/i);
    await expect(ligne).toContainText('118');
  });

  test('rapports et tableau de bord cohérents', async ({ page }) => {
    await loginAsAdmin(page);
    const annee = new Date().getFullYear();
    const b = await (await api(page, 'get', `/rapports/balance?exercice=${annee}`)).json();
    expect(b.data.total_debit).toBe(b.data.total_credit);

    for (const route of ['/rapports', '/dashboard', '/grand-livre', '/tiers']) {
      await page.goto(route);
      await page.waitForLoadState('networkidle');
      await expect(page.locator('h1').first()).toBeVisible();
      await expect(page.locator('.alert-danger')).toHaveCount(0);
    }
  });
});
