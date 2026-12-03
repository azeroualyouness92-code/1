# AZER Portail — Portail Groupe (AZER ADVISERS)

Portail interne de la société mère **AZER ADVISERS** (Kénitra — conseil de gestion & accompagnement) pour piloter ses filiales (mère + filiales ajoutées une par une) : visibilité générale (CA, bénéfice, rentabilité, objectifs, graphiques), puis par société : employés, clients, tâches, factures, documents. Devise : **MAD**, suivi **mensuel**.

100 % bibliothèque standard Python 3 + template CSS **Pico v2.1.1 (MIT)** téléchargé et servi localement (`static/pico.min.css`, voir `static/ATTRIBUTION.md`). Aucune dépendance à installer.

## Lancer

```bash
cd portail
python3 app.py
```

Ouvrir [http://127.0.0.1:8000](http://127.0.0.1:8000).

## v7 — Portail holding à deux niveaux (connexion → société mère → société au choix)

- Après connexion, **l'admin arrive sur `/portail`** : un hub avec une **carte par société** (mère en premier, badge « Société mère », logo, secteur/ville, CA du mois, missions en cours, tâches ouvertes/en retard, factures en attente, documents). Un clic → on entre dans la société (`/societe?id=…`).
- **Changer de société sans se reconnecter** : lien « 🏢 Portail » dans la nav + **sélecteur rapide** « Changer de société… » (admin) + bouton « 🏢 Changer de société » sur chaque page société.
- **Responsable/employé** : à la connexion, il arrive **directement dans sa propre société** (`/societe?id=…`) ; `/` et `/portail` le redirigent vers elle. Chacun remplit sa société au fur et à mesure du travail.

## v6 — Plateforme VIERGE + guide de démarrage

**Plus aucune donnée de démonstration au démarrage** : la base ne contient que le compte `admin` (mot de passe `admin123`, à changer immédiatement) et le plan comptable (comptes 411/401/4441/…). Vous ajoutez vos sociétés **une par une** avec vos vraies coordonnées.

**Procédure pas à pas** (le même guide s'affiche sur la page d'accueil tant qu'il n'y a aucune société) :
1. Se connecter `admin` / `admin123`, puis **changer le mot de passe admin** : `python3 ajouter_employe.py --username admin --password "NOUVEAU" --nom "Admin" --societe 1 --role admin` (met à jour le compte existant).
2. **Créer la société mère** (AZER ADVISERS SARL AU) avec le formulaire de la page d'accueil — la 1ʳᵉ société créée devient automatiquement la société mère — puis **chaque filiale** avec le même formulaire.
3. **Créer les comptes employés/responsables** : bouton « + Employé » (admin) ou en ligne de commande : `python3 ajouter_employe.py --username nadia --password "Secret123!" --nom "Nadia Benali" --poste "Chef de projet" --email "nadia@azer.ma" --societe 2 --role responsable`
4. Sur chaque **page société** : compléter la fiche (✏️, admin : RC, ICE, NIF, CNSS, patente, banque, RIB, logo…), ajouter clients, factures (saisie ou import PDF → OCR), missions + tâches + planning, documents juridiques.
5. **Comptabilité** : CA/dépenses automatiques depuis les factures ; exports Sage `.mae` à déposer dans `portail/imports/` → « Importer Sage » → aperçu → valider.
6. **Recherche globale** en haut de chaque page (société, n° facture, tâche, document…).

**Remise à zéro manuelle** (si besoin d'effacer toutes les données) : `python3 raz.py --yes` — supprime sociétés/employés/factures/documents/écritures + fichiers uploadés, garde le compte admin + le plan comptable.

> Les données de démo existent toujours pour les tests (`db.seed_demo()`), mais ne sont **jamais** chargées au démarrage.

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
