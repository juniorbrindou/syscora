import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { initMobileTables } from './mobile-tables';

const tableHtml = (cls: string) => `
  <table class="${cls}">
    <thead><tr><th>Numéro</th><th> Montant </th><th>Statut</th></tr></thead>
    <tbody>
      <tr><td>F-1</td><td>100</td><td>EMISE</td></tr>
      <tr><td colspan="3">Aucun résultat</td></tr>
    </tbody>
  </table>`;

const attendre = () => new Promise<void>(r => setTimeout(r, 60));

describe('initMobileTables', () => {
  let stop: () => void;
  beforeEach(() => { document.body.innerHTML = ''; });
  afterEach(() => stop?.());

  it('étiquette chaque cellule avec l\'en-tête de sa colonne', () => {
    document.body.innerHTML = tableHtml('data-table');
    stop = initMobileTables();
    const tds = document.querySelectorAll('tbody tr:first-child td');
    expect([...tds].map(td => td.getAttribute('data-label'))).toEqual(['Numéro', 'Montant', 'Statut']);
  });

  it('marque la ligne à colspan comme pleine largeur, sans libellé', () => {
    document.body.innerHTML = tableHtml('data-table');
    stop = initMobileTables();
    const td = document.querySelector('td[colspan]')!;
    expect(td.classList.contains('td-full')).toBe(true);
    expect(td.hasAttribute('data-label')).toBe(false);
  });

  it('ignore les tableaux compacts de saisie', () => {
    document.body.innerHTML = tableHtml('data-table data-table--compact');
    stop = initMobileTables();
    expect(document.querySelector('td[data-label]')).toBeNull();
  });

  it('étiquette aussi les lignes ajoutées après coup', async () => {
    document.body.innerHTML = tableHtml('data-table');
    stop = initMobileTables();
    const tr = document.createElement('tr');
    tr.innerHTML = '<td>F-2</td><td>200</td><td>PAYEE</td>';
    document.querySelector('tbody')!.appendChild(tr);
    await attendre();
    expect(tr.children[1].getAttribute('data-label')).toBe('Montant');
  });
});
