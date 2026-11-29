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

## Structure

- `app.py` — serveur HTTP, routes, droits, upload/download, endpoint chat
- `db.py` — schéma SQLite v2 + données de démo (mère + 14 filiales, clients, objectifs, tâches, factures, KPI 3 mois, documents)
- `views.py` — pages HTML + thème (Pico en base, thème perso par-dessus)
- `charts.py` — graphiques SVG (barres, donut, courbe, progression)
- `ocr.py` — extraction texte facture + parsing + génération du PDF de démo
- `chatbot.py` — assistant rule-based
- `test_app.py` — tests (`python3 -m pytest test_app.py` ou exécution manuelle)
- `static/` — template Pico (MIT) + attribution
- `uploads/` — fichiers uploadés (gitigné)

## Tests

```bash
python3 -m pytest test_app.py -q     # si pytest est installé
```

## Production (plus tard)

- Héberger avec HTTPS, session sécurisée, CSRF sur les formulaires.
- Installer `pypdf` (PDF) et `pytesseract` + Tesseract (images) pour l'OCR complet.
- Brancher un vrai LLM pour le chat (clé API).
- Sauvegarder `portail.db` et `uploads/` régulièrement.
