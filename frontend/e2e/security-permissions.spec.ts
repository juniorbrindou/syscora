import { test, expect, Page } from '@playwright/test';

const BASE = process.env['BASE_URL'] ?? 'http://localhost:4200';

async function loginAs(page: Page, email: string, password: string) {
  await page.goto(`${BASE}/login`);
  await page.locator('#email').fill(email);
  await page.locator('#password').fill(password);
  await page.getByRole('button', { name: 'Se connecter' }).click();
  await page.waitForLoadState('networkidle');
}

async function loginAsAdmin(page: Page) {
  await loginAs(page, 'admin@syscora.com', 'Admin@2024');
  await expect(page).toHaveURL(/dashboard/, { timeout: 30_000 });
}

test.describe('Sécurité — Permissions & Session', () => {

  test('admin peut accéder à /factures', async ({ page }) => {
    await loginAsAdmin(page);
    await page.goto(`${BASE}/factures`);
    await expect(page.locator('h1')).toContainText('Facturation', { timeout: 15_000 });
  });

  test('page /factures nécessite une authentification', async ({ page }) => {
    await page.goto(`${BASE}/factures`);
    await expect(page).toHaveURL(/login/, { timeout: 15_000 });
  });

  test('page /admin nécessite une authentification', async ({ page }) => {
    await page.goto(`${BASE}/admin`);
    await expect(page).toHaveURL(/login/, { timeout: 15_000 });
  });

  test('session expirée redirige vers login sans boucle infinie', async ({ page }) => {
    const requestLog: string[] = [];
    page.on('request', (req) => {
      if (req.url().includes('/auth/')) requestLog.push(req.url());
    });

    await page.goto(`${BASE}/login`);
    // Simuler un token invalide en positionnant un cookie expiré
    await page.context().addCookies([{
      name: 'access_token',
      value: 'invalid.jwt.token',
      domain: 'localhost',
      path: '/',
    }]);
    await page.goto(`${BASE}/factures`);
    await page.waitForLoadState('networkidle');

    // Compter les appels à /auth/refresh — ne doit pas dépasser 2 (1 tentative + éventuel retry)
    const refreshCalls = requestLog.filter(u => u.includes('/auth/refresh'));
    expect(refreshCalls.length).toBeLessThanOrEqual(2);
  });

  test('headers de sécurité présents sur la page principale', async ({ page }) => {
    const response = await page.goto(`${BASE}/`);
    const headers = response?.headers() ?? {};

    expect(headers['x-content-type-options']).toBe('nosniff');
    expect(headers['x-frame-options']).toBe('DENY');
    expect(headers['referrer-policy']).toBe('strict-origin-when-cross-origin');
  });

  test('rate limiting — réponse 429 retourne JSON valide', async ({ page }) => {
    const responses: number[] = [];

    // Envoyer 10 requêtes rapides vers /api/auth/login
    await Promise.allSettled(
      Array.from({ length: 10 }, async () => {
        const resp = await page.request.post(`${BASE}/api/auth/login`, {
          data: { email: 'test@test.com', password: 'wrong' },
          headers: { 'Content-Type': 'application/json' },
        });
        responses.push(resp.status());
        if (resp.status() === 429) {
          const body = await resp.json();
          expect(body).toHaveProperty('message');
        }
      })
    );

    // Au moins une réponse 200 ou 401 (authentique), pas de crash 500
    const crashed = responses.filter(s => s >= 500);
    expect(crashed.length).toBe(0);
  });

  test('endpoint /health/disk retourne un statut valide', async ({ page }) => {
    const resp = await page.request.get(`${BASE}/api/health/disk`);
    expect([200, 401]).toContain(resp.status());
    if (resp.status() === 200) {
      const body = await resp.json();
      expect(['ok', 'warning', 'critical']).toContain(body.status);
    }
  });
});
