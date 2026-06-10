# TICKET-128 — api.service Angular : clôture + interfaces TS

| Champ | Valeur |
|---|---|
| **Epic** | 5 — Reporting analytique & Clôture d'exercice |
| **Version cible** | v5.0.0 |
| **Phase** | 6 — Frontend clôture |
| **Priorité** | P1 |
| **Statut** | terminé |
| **Module** | Frontend / Service |
| **Effort estimé** | S |
| **Assigné à** | Agent IA |
| **Assigné le** | 2026-06-10 |
| **Traité par** | Agent IA |
| **Traité le** | 2026-06-10 |
| **Dépendances** | 121 |

## Contexte

Les endpoints de clôture d'exercice (ticket 121) sont prêts côté backend. Avant de créer l'UI (ticket 129), il faut câbler les appels HTTP dans `api.service.ts` et définir les interfaces TypeScript correspondantes.

## Objectif

Étendre `frontend/src/app/services/api.service.ts` et `frontend/src/app/models/index.ts` pour la clôture d'exercice.

## Critères d'acceptation

- [x] `frontend/src/app/models/index.ts` — ajout des interfaces :
  ```typescript
  export type ExerciceStatut = 'OUVERT' | 'EN_COURS_CLOTURE' | 'CLOS';

  export interface ExerciceComptable {
    id: number;
    annee: number;
    date_debut: string;
    date_fin: string;
    statut: ExerciceStatut;
    date_cloture: string | null;
    clos_par_id: number | null;
    resultat_net: number | null;
    ecritures_resultat_generees: boolean;
    report_a_nouveau_genere: boolean;
    created_at: string;
    updated_at: string;
  }

  export interface ExerciceComptableCreate {
    annee: number;
    date_debut: string;
    date_fin: string;
  }

  export interface PreviewCloture {
    resultat_net: number;
    total_charges: number;
    total_produits: number;
    nb_ecritures_charges: number;
    nb_ecritures_produits: number;
    warnings: string[];
  }
  ```

- [x] `frontend/src/app/services/api.service.ts` — ajout des méthodes :
  ```typescript
  // Exercices
  getExercices(params?: { annee?: number; statut?: string }): Observable<PaginatedResponse<ExerciceComptable>>
  getExercice(id: number): Observable<ApiResponse<ExerciceComptable>>
  createExercice(data: ExerciceComptableCreate): Observable<ApiResponse<ExerciceComptable>>
  updateExercice(id: number, data: Partial<ExerciceComptableCreate>): Observable<ApiResponse<ExerciceComptable>>
  previewCloture(id: number): Observable<ApiResponse<PreviewCloture>>
  executerCloture(id: number): Observable<ApiResponse<ExerciceComptable>>
  annulerCloture(id: number): Observable<ApiResponse<ExerciceComptable>>
  ```

- [x] Les URLs correspondent exactement aux endpoints backend `/api/exercices/...`
- [x] Aucune régression sur les méthodes existantes de `api.service.ts`
- [x] `npm test` passe

## Definition of Done

- Service et modèles TS en place, prêts pour l'UI
- Ticket archivé dans `tickets/Epic 5/`

## Fichiers impactés

- `frontend/src/app/services/api.service.ts`
- `frontend/src/app/models/index.ts`
