import { TauxTVA } from '../models';

/** Taux normal (le plus élevé) ; 0 si la liste est vide. */
export function defaultTvaId(taux: TauxTVA[]): number {
  if (!taux.length) return 0;
  return taux.reduce((a, b) => (b.taux > a.taux ? b : a)).id;
}

/** Affecte le taux par défaut aux lignes dont le taux n'est pas encore choisi. */
export function appliquerTvaParDefaut<T extends { taux_tva_id: number }>(lignes: T[], taux: TauxTVA[]): void {
  const id = defaultTvaId(taux);
  if (!id) return;
  for (const l of lignes) if (!l.taux_tva_id) l.taux_tva_id = id;
}
