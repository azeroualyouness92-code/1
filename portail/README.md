# AZER Portail — Portail Groupe (AZER ADVISERS)

Portail interne de la société mère **AZER ADVISERS** (Kénitra — conseil de gestion & accompagnement) pour piloter ses **14 filiales** : visibilité générale (CA, bénéfice, rentabilité, objectifs, graphiques), puis par société : employés, clients, tâches, factures, documents. Devise : **MAD**, suivi **mensuel**.

100 % bibliothèque standard Python 3 + template CSS **Pico v2.1.1 (MIT)** téléchargé et servi localement (`static/pico.min.css`, voir `static/ATTRIBUTION.md`). Aucune dépendance à installer.

## Lancer

```bash
cd portail
python3 app.py
```

Ouvrir [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Comptes de démonstration

| Compte | Mot de passe | Rôle |
|---|---|---|
| `admin` | `admin123` | admin (voit tout, saisit tout) |
| `resp_travaux` | `Travaux2025!` | responsable de la filiale AZER Travaux (id 2) |
| `resp_digital` | `Digital2025!` | responsable de la filiale AZER Digital (id 3) |

À changer en production. Mots de passe hachés (PBKDF2-SHA256 + sel), jamais en clair.

Créer un compte en ligne de commande :
```bash
python3 ajouter_employe.py --username nadia --password "Secret123!" --nom "Nadia Benali" --poste "Chef de projet" --email "nadia@azer.ma" --societe 4 --role responsable
```

## Fonctionnalités

- **Tableau de bord (admin)** : KPIs consolidés du mois (CA, dépenses, bénéfice, marge, tâches, créances impayées), alertes, graphiques SVG (bénéfice par société, donut des tâches, courbe CA 3 mois), tableau des 15 sociétés avec objectif atteint %, formulaires « ajouter une filiale » et « saisir les KPI du mois ».
- **Page société** : vue d'ensemble (courbe CA/dépenses 3 mois), objectifs avec barres de progression (liés aux tâches), tâches, employés (avec compte), clients, factures reçues/émises (statuts : brouillon, à venir, émise, payée, impayée), documents de la société + formulaires d'ajout.
- **Calendrier** : tâches par jour du mois + **recommandations** (retards, aujourd'hui, objectifs en retard, factures en attente).
- **Import de factures (OCR)** : upload PDF/image/txt → extraction du texte (pypdf si installé, sinon couche texte PDF naive, Tesseract+pytesseract si installé pour les images) → champs extraits par regex (n°, date, échéance, fournisseur, HT, TVA, TTC) → formulaire pré-rempli **avec la source visible à côté** pour vérification → validation. La source reste téléchargeable depuis la facture (bouton « source »).
- **Espace documentaire** : upload (PDF, images, txt, csv, Office, zip — max 10 Mo), recherche par nom, filtre par société, téléchargement, suppression (admin). Stockage dans `portail/uploads/` (non versionné).
- **Assistant IA (chat)** : `/chat` — assistant intégré hors-ligne basé sur tes données (tâches du jour, retards, objectifs, factures, résumé, société X). Point d'extension prévu pour brancher un LLM via clé API.
- **Droits** : admin = tout ; responsable = sa société en édition ; employé = lecture seule de sa société.

## v5 — Plus simple : recherche globale + interface désencombrée

- **Recherche globale** dans l'en-tête de toutes les pages (`/recherche?q=…`) : sociétés, missions, tâches, factures (n°, fournisseur, prestation → lien vers le document), documents, employés, clients, écritures compta. Résultats **groupés par type, triés par pertinence** (correspondance exacte > début > contient), **surlignés** (`<mark>`), **cliquables vers la source**, et **limités à votre société** pour les non-admin.
- **Page société simplifiée** : 11 onglets → **6 onglets** (Accueil · Missions & planning · Tâches · Factures · Juridique & documents · Employés & clients). Les ancres `#taches`, `#factures`… sont inchangées (les liens existants continuent de fonctionner).
- Onglets comptabilité réduits (les pages Détail CA / Dépenses restent accessibles via les cartes cliquables de la vue d'ensemble).
- Correction de robustesse du seed : les dates de démo restent dans le mois courant même si on lance l'app le 1er du mois (`month_day`).

## v4 — Plateforme par société : missions, planning Gantt, dossier juridique

Chaque société a sa **plateforme dédiée** sur `/societe?id=…` avec trois nouveaux onglets :

- **Missions** : ajouter des missions (titre, client, description, dates début/fin, budget MAD, statut : préparation / en cours / en pause / terminée), changer le statut en un clic, supprimer. L'avancement (%) est calculé depuis les tâches liées. Les tâches peuvent être rattachées à une mission (sélecteur « Mission » dans le formulaire de tâche).
- **Planning** : **diagramme de Gantt** façon Monday/Asana/TeamGantt, généré en SVG : une barre par mission (couleur selon le statut, remplissage = avancement), un losange par tâche à son échéance (vert/bleu/ambre selon le statut), ligne rouge « aujourd'hui », navigation mois précédent/suivant (`?mois=AAAA-MM`).
- **Juridique** : **dossier juridique dédié** par société — upload de documents (PDF, images, Office…) catégorisés (Statuts, RC/ICE/TP, Contrat, Acte notarié, Contentieux, Social, Fiscal, Autre), téléchargement et suppression. Les documents juridiques restent aussi visibles dans l'espace documentaire global.
- L'assistant IA répond aussi aux questions sur les missions (« missions en cours ? »).
- **Recommandations suivables** : chaque recommandation (tableau de bord, calendrier, assistant IA) est un **lien cliquable vers sa source** — tâche → page société#tâches, facture → balance âgée, objectif → page société#objectifs. Un panneau « Recommandations du moment » regroupe tout sur le tableau de bord.
- Migration auto v3→v4 (nouvelles colonnes `tasks.mission_id`, `documents.categorie`, table `missions`) + données de démo (missions, tâches liées, documents juridiques) injectées à la migration.

## v3 — Fiche société & Comptabilité groupe

- **Fiche société complète** (`/societe?id=…` onglet « Fiche », éditable par l'admin via `/societe/editer`) : forme juridique, capital, RC, ICE, NIF, CNSS, patente, date de création, adresse, ville, région, téléphone, email, site web, banque, agence, RIB, statut, couleur de marque, description, objectif CA + **logo optionnel uploadé dans l'app** (affiché sur la fiche et le tableau de bord). Bouton **Imprimer / PDF** (impression navigateur).
- **Comptabilité intégrée** (`/compta`) : le **CA est intégré automatiquement** depuis les factures émises (HT par mois) et les dépenses depuis les factures reçues. Chaque facture génère automatiquement ses écritures (émise → `411D / 7071C / 4441C` journal VTE ; reçue → `6111D / 3441D / 401C` journal ACH ; payée → règlement BNQ `5121` ↔ `411`/`401`). Saisie manuelle d'écritures OD avec **contrôle débit = crédit**, plan comptable PCGM simplifié extensible, rapports : **journal, grand livre, balance, déclaration TVA (4441 − 3441), CPC, balance âgée clients/fournisseurs**, trésorerie (compte 5121) et **vue consolidée du groupe** avec élimination des prestations inter-sociétés (factures AZER ADVISERS → filiales).
- **Import Sage i7 / 100 (`.mae`)** : déposer le fichier dans **`portail/imports/`** (voir `imports/LISEZMOI.txt`) ou l'uploader dans `/compta/import`. Le parser tolérant reconnaît les exports délimités (`|`, `;`, tab, `,`) avec en-tête, le format positionnel i7 (`EcrXXXXX.DAT`) et le CSV. Aperçu pièce par pièce avec contrôle d'équilibre avant **validation** (les pièces déséquilibrées sont signalées et ignorées). Historique des lots dans la page d'import.
- **Droits compta** : admin = tout (y compris consolidé « groupe » et régénération) ; responsable = lecture/édition de sa société uniquement.

## Structure

- `app.py` — serveur HTTP, routes, droits, upload/download, compta, import Sage
- `db.py` — schéma SQLite **v4** (migrations auto) + données de démo (mère + 14 filiales, clients, objectifs, missions + tâches, factures, KPI 3 mois, documents juridiques, compta)
- `compta.py` — plan comptable, écritures (validation équilibre), rapports (journal, grand livre, balance, TVA, CPC, balance âgée, consolidé), parser `.mae`
- `views.py` — pages HTML + thème (Pico en base, thème perso par-dessus) + fiches compta
- `charts.py` — graphiques SVG (barres, donut, courbe, progression, **Gantt**)
- `ocr.py` — extraction texte facture + parsing + génération du PDF de démo
- `chatbot.py` — assistant rule-based
- `test_app.py` — tests (`python3 -m pytest test_app.py` ou exécution manuelle)
- `static/` — template Pico (MIT) + attribution
- `uploads/` — fichiers uploadés (gitigné)
- `imports/` — zone de dépôt des fichiers Sage `.mae` (gitigné)

## Tests

```bash
python3 -m pytest test_app.py -q     # si pytest est installé
```

## Production (plus tard)

- Héberger avec HTTPS, session sécurisée, CSRF sur les formulaires.
- Installer `pypdf` (PDF) et `pytesseract` + Tesseract (images) pour l'OCR complet.
- Brancher un vrai LLM pour le chat (clé API).
- Sauvegarder `portail.db` et `uploads/` régulièrement.
