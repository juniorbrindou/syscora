import { expect, Page, APIRequestContext } from '@playwright/test';

export const ADMIN_EMAIL = 'admin@syscora.com';
export const ADMIN_PASSWORD = 'Admin@2024';

type Cookies = Awaited<ReturnType<ReturnType<Page['context']>['cookies']>>;
let sessionAdmin: { cookies: Cookies; at: number } | null = null;
const VALIDITE_SESSION_MS = 10 * 60_000;   // jeton d'accès : 15 min

/**
 * Connecte l'administrateur. L'API limite les connexions à 5 par minute et par IP :
 * la session est donc ouverte une fois par l'interface puis réutilisée (cookies) par les tests suivants.
 */
export async function loginAsAdmin(page: Page): Promise<void> {
  if (sessionAdmin && Date.now() - sessionAdmin.at < VALIDITE_SESSION_MS) {
    await page.context().addCookies(sessionAdmin.cookies);
    await page.goto('/dashboard');
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 30_000 });
    return;
  }
  await connexionParFormulaire(page);
  sessionAdmin = { cookies: await page.context().cookies(), at: Date.now() };
}

/** À appeler quand un test révoque la session (déconnexion) : la suivante devra se reconnecter. */
export function invaliderSession(): void {
  sessionAdmin = null;
}

export async function connexionParFormulaire(page: Page): Promise<void> {
  for (let essai = 0; essai < 2; essai++) {
    await page.goto('/login');
    await page.locator('#email').fill(ADMIN_EMAIL);
    await page.locator('#password').fill(ADMIN_PASSWORD);
    await page.getByRole('button', { name: 'Se connecter' }).click();
    const limite = page.getByText(/Trop de tentatives/i);
    const reussi = page.waitForURL(/\/dashboard/, { timeout: 15_000 }).then(() => true).catch(() => false);
    if (await reussi) return;
    if (essai === 0 && (await limite.isVisible().catch(() => false))) {
      await page.waitForTimeout(61_000);   // fenêtre du limiteur : 5 connexions / 60 s
      continue;
    }
    break;
  }
  await expect(page).toHaveURL(/\/dashboard/, { timeout: 5_000 });
}

/** Aucune barre de défilement horizontale sur la page (viewport étroit). */
export async function pasDeDefilementHorizontal(page: Page): Promise<void> {
  const [scrollW, innerW] = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  expect(scrollW, `scrollWidth ${scrollW} > largeur ${innerW}`).toBeLessThanOrEqual(innerW);
}

/** Cellules de tableau toutes lisibles : aucune ne dépasse du viewport. */
export async function aucuneCelluleHorsEcran(page: Page): Promise<void> {
  const hors = await page.evaluate(() => {
    const W = window.innerWidth;
    return [...document.querySelectorAll('tbody td')]
      .filter(td => td.getBoundingClientRect().width > 0 && td.getBoundingClientRect().right > W + 1)
      .length;
  });
  expect(hors).toBe(0);
}

export async function csrf(page: Page): Promise<Record<string, string>> {
  const cookies = await page.context().cookies();
  const t = cookies.find(c => c.name === 'csrf_token')?.value;
  return t ? { 'X-CSRF-Token': t } : {};
}

/** Appel API authentifié par la session du navigateur (pour préparer des données). */
export async function api(page: Page, method: 'get' | 'post' | 'patch' | 'delete', url: string, data?: unknown) {
  const req: APIRequestContext = page.request;
  const headers = await csrf(page);
  const resp = await req[method](`/api${url}`, { headers, ...(data !== undefined ? { data } : {}) });
  return resp;
}
