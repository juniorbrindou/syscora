/** Classe de badge par type d'axe analytique — palette dédiée (voir styles.css). */
export function axeTypeBadgeClass(type: string | undefined): string {
  switch (type) {
    case 'PROJET': return 'badge--axe-projet';
    case 'CENTRE_COUT': return 'badge--axe-centre-cout';
    case 'DEPARTEMENT': return 'badge--axe-departement';
    default: return 'badge--neutral';
  }
}
