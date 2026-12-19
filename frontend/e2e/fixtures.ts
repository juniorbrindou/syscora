/** Données de préparation par l'API : chaque spec crée ce dont il a besoin (plus de dépendance au seed de démo). */
import { expect, Page } from '@playwright/test';
import { api } from './helpers';

export const unique = (): string => Date.now().toString(36).toUpperCase() + Math.floor(Math.random() * 1000);

async function tvaNormale(page: Page): Promise<number> {
  const tvas = (await (await api(page, 'get', '/pcg/tva')).json()).data as { id: number; taux: number }[];
  return tvas.reduce((a, b) => (b.taux > a.taux ? b : a)).id;
}

async function compte(page: Page, numero: string) {
  const r = await (await api(page, 'get', `/pcg/comptes?limit=100&search=${numero}`)).json();
  return (r.data as any[]).find(c => c.numero.startsWith(numero));
}

/** Facture de vente émise dont l'échéance est dépassée (ou récente si joursDeRetard = 0). */
export async function factureEmise(page: Page, joursDeRetard = 60): Promise<{ id: number; numero: string }> {
  const ref = unique();
  const c411 = await compte(page, '411');
  const tiers = await (await api(page, 'post', '/tiers', {
    code: `C${ref}`.slice(0, 20), raison_sociale: `Client ${ref}`, type: 'CLIENT', code_pays: 'CI',
    email: 'client.e2e@example.com', compte_client_id: c411.id,
  })).json();
  expect(tiers.success).toBe(true);
  const date = new Date(Date.now() - (joursDeRetard + 30) * 86_400_000).toISOString().slice(0, 10);
  const f = (await (await api(page, 'post', '/factures', {
    tiers_id: tiers.data.id, type: 'VENTE', date_facture: date,
    date_echeance: new Date(Date.parse(date) + 30 * 86_400_000).toISOString().slice(0, 10),
    lignes: [{ designation: 'Prestation E2E', quantite: 2, prix_unitaire_ht: 50000, taux_tva_id: await tvaNormale(page) }],
  })).json()).data;
  expect((await api(page, 'patch', `/factures/${f.id}/emettre`)).status()).toBe(200);
  return { id: f.id, numero: f.numero };
}

/** Deux axes, un compte analytique de charge (code en « 6… ») et quelques écritures datées de `annee`. */
export async function analytique(page: Page, annee: number, nbEcritures = 3) {
  const ref = unique();
  const axe = async (suffixe: string) => (await (await api(page, 'post', '/axes', {
    code: `AX${suffixe}${ref}`.slice(0, 20), libelle: `Axe ${suffixe} ${ref}`, type: 'CENTRE_COUT',
  })).json()).data;
  const a = await axe('A');
  const b = await axe('B');
  const cpt = (await (await api(page, 'post', '/comptes', {
    code: `6${ref}`.slice(0, 20), libelle: `Charge E2E ${ref}`, type: 'CHARGE',
  })).json()).data;
  for (let i = 0; i < nbEcritures; i++) {
    const r = await api(page, 'post', '/ecritures', {
      date_ecriture: `${annee}-0${i + 3}-10T00:00:00Z`, libelle: `Charge E2E ${ref} ${i}`, montant: 10000 * (i + 1),
      sens: 'DEBIT', devise: 'XOF', compte_id: cpt.id, axe_id: (i % 2 ? b : a).id,
    });
    expect(r.status()).toBe(201);
  }
  return { ref, axeA: a, axeB: b, compte: cpt };
}

export async function regleRepartition(page: Page, libelle: string, axeAId: number, axeBId: number, prefix: string) {
  const r = await api(page, 'post', '/regles-repartition', {
    libelle, type_cle: 'FIXE', compte_prefix: prefix, is_active: true,
    lignes: [{ axe_id: axeAId, pourcentage: 70 }, { axe_id: axeBId, pourcentage: 30 }],
  });
  expect(r.status()).toBe(201);
  return (await r.json()).data;
}

export async function article(page: Page): Promise<{ id: number; code: string }> {
  const code = `ART-${unique()}`;
  const r = await api(page, 'post', '/articles', {
    code, designation: `Article ${code}`, type: 'SERVICE', prix_unitaire_ht: 420, taux_tva_id: await tvaNormale(page),
  });
  expect(r.status()).toBe(201);
  return { id: (await r.json()).data.id, code };
}
