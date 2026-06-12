# Guide utilisateur — Cycle de vente & facturation électronique (Epic 7)

Ce guide couvre les fonctionnalités livrées en v7.0.0 : catalogue articles, devis,
factures récurrentes, pièces jointes et export Factur-X.

---

## 1. Catalogue articles (`/articles`)

Le catalogue centralise vos produits et services pour fiabiliser la saisie.

- **Créer un article** : code unique (ex. `SRV-CONSEIL`), désignation, type (Produit/Service),
  prix unitaire HT et taux de TVA par défaut.
- **Utilisation** : dans les formulaires de facture, devis et facture récurrente, la colonne
  « Article » de chaque ligne prérémplit désignation, prix et TVA. Les valeurs restent modifiables.
- **Suppression** : un article référencé par un devis ou un modèle récurrent n'est jamais supprimé,
  il est **désactivé** (il disparaît des pickers mais l'historique reste intact).

## 2. Devis (`/devis`)

### Cycle de vie

```
BROUILLON → ENVOYÉ → ACCEPTÉ → CONVERTI (facture)
                   ↘ REFUSÉ
                   ↘ EXPIRÉ (date de validité dépassée)
```

- Seul un devis **brouillon** est modifiable ou supprimable.
- Un devis **envoyé** dont la date de validité est passée s'affiche **expiré** automatiquement ;
  il ne peut plus être accepté.
- **Conversion** : un devis accepté se convertit en un clic en facture **brouillon** (type VENTE).
  La facture reprend les lignes et totaux du devis ; sa référence externe pointe vers le numéro
  du devis. Elle suit ensuite le circuit normal (émission → écriture comptable → PDF).
- **PDF** : disponible dès l'envoi, avec date de validité et zone « bon pour accord ».

## 3. Factures récurrentes (`/factures-recurrentes`)

Pour les abonnements et prestations périodiques (loyers, maintenance…).

- **Modèle** : libellé, client, périodicité (mensuelle, trimestrielle, semestrielle, annuelle),
  jour d'émission (1–28), date de début, date de fin optionnelle, délai d'échéance, lignes.
- **Génération automatique** : un traitement quotidien (06:00 UTC) crée une facture **brouillon**
  pour chaque modèle arrivé à échéance, puis avance la prochaine date. L'émission comptable
  reste une action manuelle.
- **« Générer maintenant »** : crée immédiatement la facture sans attendre l'échéance.
- **Pause / reprise** : un modèle en pause est ignoré par le traitement quotidien.
- En cas d'interruption du serveur, le rattrapage génère **une seule** facture (pas de rafale).

## 4. Pièces jointes

Attachez des justificatifs (PDF, images, Excel, CSV — 10 Mo max) via le bouton **📎** présent sur :

- les factures (`/factures`),
- les devis (`/devis`),
- les avoirs (`/avoirs`).

Les fichiers sont stockés sous identifiant aléatoire, le type réel du fichier est vérifié
(un exécutable renommé en `.pdf` est rejeté), et le téléchargement restitue le nom d'origine.
**Backup** : les fichiers vivent dans le volume Docker `tenants_files_data` — voir
[BACKUP-RESTORE.md](./BACKUP-RESTORE.md).

## 5. Factur-X — facturation électronique

> **Réforme française** : réception obligatoire pour toutes les entreprises en **septembre 2026**,
> émission PME en **septembre 2027**. Le format pivot est Factur-X (PDF/A-3 + XML EN 16931).

### Prérequis (informations légales)

| Où | Champs requis |
|---|---|
| Paramètres société (`/settings/parametres-societe`) | nom, adresse, SIRET, n° TVA intracommunautaire |
| Fiche tiers (`/tiers`) | raison sociale, adresse, SIRET, n° TVA intracommunautaire |

### Export

1. Émettez la facture (type **VENTE** uniquement).
2. Cliquez **Factur-X** sur la ligne de la facture.
3. Si des informations légales manquent, une fenêtre liste précisément les champs à compléter
   avec des liens vers les fiches concernées.
4. Sinon, le fichier `facturx-<numéro>.pdf` est téléchargé : un PDF lisible normalement,
   contenant le XML structuré conforme **EN 16931** (validé contre les schémas officiels).

Un fichier d'exemple est fourni : [exemples/facture-facturx-exemple.pdf](./exemples/facture-facturx-exemple.pdf).
