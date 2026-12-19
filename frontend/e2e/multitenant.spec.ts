/**
 * E2E Playwright — Scénarios multi-tenant — TICKET-088
 *
 * Stratégie : les tests multi-tenant utilisent page.route() pour intercepter
 * les appels API et simuler des réponses multi-tenant sans nécessiter de
 * PostgreSQL multi-bases en CI. Les tests "live" sont annotés @live et
 * nécessitent MULTITENANT_E2E=true + une master DB configurée.
 */
import { test, expect, Page } from '@playwright/test';

const ADMIN_EMAIL    = 'admin@syscora.com';
const ADMIN_PASSWORD = 'Admin@2024';
const IS_LIVE        = process.env.MULTITENANT_E2E === 'true';

// ── Helpers ────────────────────────────────────────────────────────────────

async function mockTenantListResponse(page: Page, tenants: object[]) {
  await page.route('**/api/auth/login', async (route) => {
    const body = route.request().postDataJSON();
    if (!body?.tenant_slug) {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: { tenants },
          message: 'Sélectionnez votre société',
        }),
      });
    } else {
      await route.continue();
    }
  });
}

async function mockLoginSuccess(page: Page, tenantSlug: string, tenantName: string) {
  await page.route('**/api/auth/login', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          user: {
            id: 1,
            email: ADMIN_EMAIL,
            full_name: 'Admin Test',
            role: 'admin',
            is_active: true,
            is_verified: true,
          },
        },
        message: 'Connexion réussie',
      }),
    });
  });
  await page.route('**/api/auth/me', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          id: 1,
          email: ADMIN_EMAIL,
          full_name: 'Admin Test',
          role: 'admin',
          is_active: true,
          is_verified: true,
          permissions: ['dashboard:read'],
        },
      }),
    });
  });
}

async function mockSuperadminTenants(page: Page) {
  await page.route('**/api/superadmin/me', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ success: true, data: { email: 'superadmin@syscora.local', role: 'superadmin' } }),
    });
  });
  await page.route('**/api/superadmin/tenants', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            tenants: [
              { slug: 'cabinet-dupont', name: 'Cabinet Dupont', plan: 'PCG', status: 'active' },
              { slug: 'entreprise-alpha', name: 'Entreprise Alpha', plan: 'SYSCOHADA', status: 'trial' },
              { slug: 'old-corp', name: 'Old Corp', plan: 'PCG', status: 'suspended' },
            ],
            total: 3,
          },
        }),
      });
    } else {
      await route.continue();
    }
  });
}

// ── Tests : sélecteur de tenant ─────────────────────────────────────────────

test.describe('Login — sélecteur de tenant', () => {
  test('affiche le sélecteur quand le backend retourne une liste de sociétés', async ({ page }) => {
    const tenants = [
      { slug: 'cabinet-dupont', name: 'Cabinet Dupont', plan: 'PCG', status: 'active' },
      { slug: 'entreprise-alpha', name: 'Entreprise Alpha', plan: 'SYSCOHADA', status: 'active' },
    ];
    await mockTenantListResponse(page, tenants);

    await page.goto('/login');
    await page.locator('#email').fill(ADMIN_EMAIL);
    await page.locator('#password').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Se connecter' }).click();

    await expect(page.locator('.tenant-selector')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('.tenant-btn')).toHaveCount(2);
    await expect(page.locator('.tenant-btn').first()).toContainText('Cabinet Dupont');
    await expect(page.locator('.tenant-btn').last()).toContainText('Entreprise Alpha');
  });

  test('affiche les badges de plan corrects', async ({ page }) => {
    const tenants = [
      { slug: 'pcg-tenant', name: 'Société PCG', plan: 'PCG', status: 'active' },
      { slug: 'syscohada-tenant', name: 'Société SYSCOHADA', plan: 'SYSCOHADA', status: 'active' },
    ];
    await mockTenantListResponse(page, tenants);

    await page.goto('/login');
    await page.locator('#email').fill(ADMIN_EMAIL);
    await page.locator('#password').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Se connecter' }).click();

    await expect(page.locator('.tenant-selector')).toBeVisible({ timeout: 10_000 });

    const badges = page.locator('.tenant-badge');
    await expect(badges.nth(0)).toContainText('PCG');
    await expect(badges.nth(1)).toContainText('SYSCOHADA');

    // Le badge SYSCOHADA doit avoir la classe spéciale
    await expect(badges.nth(1)).toHaveClass(/badge-syscohada/);
  });

  test('le bouton retour cache le sélecteur', async ({ page }) => {
    const tenants = [
      { slug: 'cabinet-dupont', name: 'Cabinet Dupont', plan: 'PCG', status: 'active' },
    ];
    await mockTenantListResponse(page, tenants);

    await page.goto('/login');
    await page.locator('#email').fill(ADMIN_EMAIL);
    await page.locator('#password').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Se connecter' }).click();

    await expect(page.locator('.tenant-selector')).toBeVisible({ timeout: 10_000 });
    await page.locator('.btn-back').click();

    await expect(page.locator('.login-form')).toBeVisible();
    await expect(page.locator('.tenant-selector')).not.toBeVisible();
  });

  test('sélection d\'un tenant déclenche une seconde requête avec tenant_slug', async ({ page }) => {
    const tenants = [
      { slug: 'cabinet-dupont', name: 'Cabinet Dupont', plan: 'PCG', status: 'active' },
    ];

    let secondRequestBody: any = null;
    await page.route('**/api/auth/login', async (route) => {
      const body = route.request().postDataJSON();
      if (!body?.tenant_slug) {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ success: true, data: { tenants } }),
        });
      } else {
        secondRequestBody = body;
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            success: true,
            data: {
              user: {
                id: 1, email: ADMIN_EMAIL, full_name: 'Admin',
                role: 'admin', is_active: true, is_verified: true,
              },
            },
          }),
        });
      }
    });

    await page.route('**/api/auth/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: { id: 1, email: ADMIN_EMAIL, full_name: 'Admin', role: 'admin', is_active: true, is_verified: true, permissions: [] },
        }),
      });
    });

    await page.goto('/login');
    await page.locator('#email').fill(ADMIN_EMAIL);
    await page.locator('#password').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Se connecter' }).click();

    await expect(page.locator('.tenant-selector')).toBeVisible({ timeout: 10_000 });
    await page.locator('.tenant-btn').first().click();

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 15_000 });
    expect(secondRequestBody?.tenant_slug).toBe('cabinet-dupont');
  });

  test('affiche une erreur si aucune société n\'est disponible', async ({ page }) => {
    await mockTenantListResponse(page, []);

    await page.goto('/login');
    await page.locator('#email').fill(ADMIN_EMAIL);
    await page.locator('#password').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Se connecter' }).click();

    await expect(page.locator('.alert-error')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('.alert-error')).toContainText(/aucune société/i);
  });
});

// ── Tests : page SuperAdmin ─────────────────────────────────────────────────

test.describe('SuperAdmin — gestion des tenants', () => {
  test('la page superadmin se charge', async ({ page }) => {
    await mockSuperadminTenants(page);

    await page.goto('/superadmin');
    await expect(page.locator('h1')).toContainText('Administration plateforme');
  });

  test('affiche la liste des tenants', async ({ page }) => {
    await mockSuperadminTenants(page);

    await page.goto('/superadmin');
    await expect(page.locator('.tenants-table')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('tbody tr')).toHaveCount(3);
  });

  test('les statuts sont affichés avec les bonnes couleurs', async ({ page }) => {
    await mockSuperadminTenants(page);

    await page.goto('/superadmin');
    await expect(page.locator('.status-active')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('.status-suspended')).toBeVisible();
    await expect(page.locator('.status-trial')).toBeVisible();
  });

  test('le formulaire de création s\'ouvre et se ferme', async ({ page }) => {
    await mockSuperadminTenants(page);

    await page.goto('/superadmin');
    await expect(page.locator('.create-card')).not.toBeVisible();

    await page.getByRole('button', { name: '+ Nouveau tenant' }).click();
    await expect(page.locator('.create-card')).toBeVisible({ timeout: 5_000 });
    await expect(page.locator('.create-form')).toBeVisible();

    await page.getByRole('button', { name: /annuler/i }).click();
    await expect(page.locator('.create-card')).not.toBeVisible();
  });

  test('le slug est auto-généré depuis le nom', async ({ page }) => {
    await mockSuperadminTenants(page);

    await page.goto('/superadmin');
    await page.getByRole('button', { name: '+ Nouveau tenant' }).click();
    await page.locator('input[formcontrolname="name"]').fill('Cabinet Dupont & Associés');

    // Attendre la mise à jour du slug (via l'événement input)
    await expect(page.locator('input[formcontrolname="slug"]')).toHaveValue(
      /cabinet-dupont/,
      { timeout: 3_000 }
    );
  });

  test('suspension d\'un tenant appelle l\'API avec le bon slug', async ({ page }) => {
    let suspendedSlug: string | null = null;

    await mockSuperadminTenants(page);
    await page.route('**/api/superadmin/tenants/*/suspend', async (route) => {
      suspendedSlug = route.request().url().split('/superadmin/tenants/')[1]?.split('/')[0] ?? null;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: null, message: 'Tenant suspendu' }),
      });
    });

    await page.goto('/superadmin');
    await expect(page.locator('.btn-warn').first()).toBeVisible({ timeout: 10_000 });
    page.on('dialog', (dialog) => dialog.accept());
    const reponse = page.waitForResponse((resp) => resp.url().includes('/suspend'));
    await page.locator('.btn-warn').first().click();

    // Attendre que l'API soit appelée
    await reponse;
    expect(suspendedSlug).toBe('cabinet-dupont');
  });
});

// ── Tests : badge tenant dans le shell ─────────────────────────────────────

test.describe('Shell — indicateur de tenant', () => {
  async function loginAndCheckShell(page: Page, tenantSlug: string, tenantName: string) {
    // Login en deux temps : liste des sociétés, puis connexion avec le tenant choisi (le shell lit le tenant du login)
    await page.route('**/api/auth/login', async (route) => {
      const body = route.request().postDataJSON();
      const data = body?.tenant_slug
        ? { user: { id: 1, email: ADMIN_EMAIL, full_name: 'Admin', role: 'admin', is_active: true, is_verified: true } }
        : { tenants: [{ slug: tenantSlug, name: tenantName, plan: 'PCG', status: 'active' }] };
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ success: true, data }) });
    });
    await page.route('**/api/auth/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: { id: 1, email: ADMIN_EMAIL, full_name: 'Admin', role: 'admin', is_active: true, is_verified: true, permissions: [] },
        }),
      });
    });
    await page.route('**/api/menu', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: [] }),
      });
    });

    await page.goto('/login');
    await page.locator('#email').fill(ADMIN_EMAIL);
    await page.locator('#password').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Se connecter' }).click();
    await page.locator('.tenant-btn').first().click();
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 15_000 });
  }

  test('le badge tenant est visible dans la sidebar après connexion', async ({ page }) => {
    await loginAndCheckShell(page, 'cabinet-dupont', 'Cabinet Dupont');

    await expect(page.locator('.tenant-badge')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('.tenant-name')).toContainText('Cabinet Dupont');
  });

  test('le badge affiche le plan du tenant', async ({ page }) => {
    await loginAndCheckShell(page, 'cabinet-dupont', 'Cabinet Dupont');

    await expect(page.locator('.tenant-plan')).toBeVisible({ timeout: 10_000 });
    await expect(page.locator('.tenant-plan')).toContainText('PCG');
  });
});

// ── Tests live (nécessitent MULTITENANT_E2E=true) ───────────────────────────

test.describe('Live — PostgreSQL multi-tenant', { annotation: { type: 'skip', description: 'Requiert MULTITENANT_E2E=true' } }, () => {
  test.skip(!IS_LIVE, 'Requiert MULTITENANT_E2E=true et une master DB PostgreSQL');

  test('login retourne plusieurs tenants pour un email multi-société', async ({ page }) => {
    await page.goto('/login');
    await page.locator('#email').fill(process.env.MULTITENANT_USER_EMAIL ?? '');
    await page.locator('#password').fill(process.env.MULTITENANT_USER_PASSWORD ?? '');
    await page.getByRole('button', { name: 'Se connecter' }).click();

    await expect(page.locator('.tenant-selector')).toBeVisible({ timeout: 15_000 });
    const count = await page.locator('.tenant-btn').count();
    expect(count).toBeGreaterThanOrEqual(2);
  });

  test('sélection d\'un tenant et navigation entre deux tenants', async ({ page }) => {
    await page.goto('/login');
    await page.locator('#email').fill(process.env.MULTITENANT_USER_EMAIL ?? '');
    await page.locator('#password').fill(process.env.MULTITENANT_USER_PASSWORD ?? '');
    await page.getByRole('button', { name: 'Se connecter' }).click();

    await expect(page.locator('.tenant-selector')).toBeVisible({ timeout: 15_000 });
    const firstName = await page.locator('.tenant-name').first().textContent();
    await page.locator('.tenant-btn').first().click();

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 20_000 });
    await expect(page.locator('.tenant-name')).toContainText(firstName?.trim() ?? '');
  });
});
