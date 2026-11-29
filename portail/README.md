# Portail Groupe

Site web interne : vous vous connectez et vous voyez l'ensemble du travail (tâches) réalisé par vos différentes sociétés et leurs employés.

## Lancer l'application

```bash
cd portail
python3 app.py
```

Puis ouvrir [http://127.0.0.1:8000](http://127.0.0.1:8000) dans un navigateur.

Aucune dépendance à installer : uniquement la bibliothèque standard de Python 3.

## Identifiants de démonstration

- Utilisateur : `admin`
- Mot de passe : `admin123`

À changer avant toute mise en production (table `users` de la base `portail.db`).

## Fonctionnement

- Connexion : mot de passe haché (PBKDF2-SHA256) + session par cookie HttpOnly (8 h).
- Tableau de bord : nombre de sociétés, d'employés, de tâches ; liste de toutes les tâches avec société, employé, statut (À faire / En cours / Terminé), échéance et dernière mise à jour.
- Filtres par société, par employé et par statut.
- Page par société : liste de ses employés (poste, email, tâches en cours) et détail de leur travail.
- Données dans `portail.db` (SQLite), créées automatiquement avec des données de démonstration au premier lancement.

## Design

L'interface s'inspire du template Framer « ConsultTitans » (consulting) : navigation fixe, bandeau hero avec gros titre et boutons d'action, cartes statistiques, pastilles de statut, grille de sociétés, formulaire en carte, pied de page. Palette crème / encre / accent lime.

## Créer un compte pour un nouvel employé

Deux façons :

1. **Depuis le site**, connecté en tant qu'administrateur : bouton « Ajouter un employé » en haut à droite, puis remplir le formulaire (société, nom, poste, email, identifiant, mot de passe). Cela crée la fiche employé et son compte de connexion (rôle `employe`).

2. **En ligne de commande**, directement dans la base `portail.db` :

```bash
python3 ajouter_employe.py --username sarah --password "MotDePasse123!" --nom "Sarah Leroy" --poste "Assistante" --email "sarah@beta.fr" --societe 2
```

Pour connaître l'id d'une société : `python3 -c "import sqlite3; print(sqlite3.connect('portail.db').execute('SELECT id, name FROM companies').fetchall())"`

Le mot de passe n'est **jamais stocké en clair** : il est haché (PBKDF2-SHA256 avec un sel aléatoire) dans la table `users`, et la fiche employé est reliée au compte via la colonne `employees.user_id`.

## Pour aller plus loin en production

- Héberger sur un serveur réel avec HTTPS (certificat SSL).
- Créer un compte par employé (les employés voient uniquement leur société).
- Ajouter des projets, des feuilles de temps, des rapports d'activité, des notifications.
- Sauvegarder régulièrement `portail.db`.
