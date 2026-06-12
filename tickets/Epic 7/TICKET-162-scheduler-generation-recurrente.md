# TICKET-162 — Scheduler — génération automatique des factures récurrentes

| Champ | Valeur |
|---|---|
| **Epic** | 7 — Cycle de vente & facturation électronique |
| **Version cible** | v7.0.0 |
| **Phase** | Backend récurrentes |
| **Priorité** | P2 |
| **Statut** | ouvert |
| **Module** | Backend / Facturation |
| **Effort estimé** | M |
| **Assigné à** | — |
| **Assigné le** | — |
| **Traité par** | — |
| **Traité le** | — |
| **Dépendances** | 161 |

## Contexte

Le backend tourne sous **gunicorn 4 workers** (Epic 6 / TICKET-151) : un scheduler naïf lancé dans chaque worker générerait chaque facture 4 fois. Il n'existe aujourd'hui aucun mécanisme de tâche planifiée dans le projet.

## Objectif

Introduire APScheduler avec un job quotidien qui génère les factures récurrentes dues, protégé par un **advisory lock PostgreSQL** pour garantir l'exécution par un seul worker.

## Conception

```python
# recurrence_service.py
LOCK_KEY = 0x5C0AA7  # constante arbitraire projet ("Syscora")

def generer_factures_dues(db: Session) -> list[Facture]:
    # SELECT ... WHERE is_active AND prochaine_emission <= now
    #            AND (date_fin IS NULL OR prochaine_emission <= date_fin)
    # pour chaque modèle : créer Facture BROUILLON + lignes copiées,
    # facture_recurrente_id posé, avancer prochaine_emission, nb_factures_generees += 1
    # désactiver le modèle si prochaine_emission > date_fin

def run_scheduled_generation():
    with engine.connect() as conn:
        acquired = conn.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": LOCK_KEY}).scalar()
        if not acquired:
            return  # un autre worker a le job
        try:
            ...
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": LOCK_KEY})
```

- `BackgroundScheduler` démarré/arrêté dans le `lifespan` de `main.py`, cron quotidien 06:00 UTC
- Rattrapage : une `prochaine_emission` en retard de plusieurs périodes génère **une seule** facture puis recale la prochaine date (pas de rafale)
- Multi-tenant : le job itère sur les tenants actifs du registre (`tenant_registry`) et traite chaque base ; en mode mono-tenant (dev) il traite `DATABASE_URL`
- Chaque génération est journalisée (logger + audit `GENERATION_RECURRENTE`)

## Critères d'acceptation

- [ ] `apscheduler>=3.10` ajouté à `requirements.txt`
- [ ] Job quotidien enregistré au démarrage, arrêt propre au shutdown (lifespan)
- [ ] Advisory lock vérifié : deux exécutions simultanées → une seule passe (test avec deux sessions)
- [ ] Idempotence : relancer le job le même jour ne crée pas de doublon (la `prochaine_emission` avancée fait foi)
- [ ] Les factures générées sont des BROUILLON ordinaires (l'émission GL reste une action utilisateur)
- [ ] `date_echeance = date émission + echeance_jours`
- [ ] Modèle arrivé à `date_fin` → désactivé automatiquement
- [ ] `POST /{id}/generer` (161) réutilise `generer_factures_dues` pour un seul modèle, hors lock

## Definition of Done

- Démo : modèle mensuel créé avec `prochaine_emission` à hier → job → facture BROUILLON visible, date avancée d'un mois

## Fichiers impactés

- `backend/recurrence_service.py` (créer)
- `backend/main.py` (lifespan scheduler)
- `backend/requirements.txt`
- `backend/routers/facturation/recurrentes.py`
- `backend/audit_service.py`
