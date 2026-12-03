import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import get_db, hash_password


def main():
    parser = argparse.ArgumentParser(description="Crée un compte de connexion et la fiche employé dans portail.db")
    parser.add_argument("--username", required=True, help="identifiant de connexion")
    parser.add_argument("--password", required=True, help="mot de passe (sera haché avant stockage)")
    parser.add_argument("--nom", required=True, help="nom complet de l'employé")
    parser.add_argument("--poste", default="", help="poste occupé")
    parser.add_argument("--email", default="", help="email professionnel")
    parser.add_argument("--societe", required=True, type=int, help="id de la société (table companies)")
    parser.add_argument("--role", default="employe", choices=["employe", "responsable", "admin"], help="rôle du compte")
    args = parser.parse_args()
    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE username = ?", (args.username,)).fetchone()
    if existing:
        if not db.execute("SELECT 1 FROM companies WHERE id = ?", (args.societe,)).fetchone():
            sys.exit("Erreur : aucune société avec l'id " + str(args.societe) + ".")
        salt, digest = hash_password(args.password)
        db.execute("UPDATE users SET salt = ?, password_hash = ?, role = ? WHERE id = ?", (salt, digest, args.role, existing["id"]))
        if not db.execute("SELECT 1 FROM employees WHERE user_id = ?", (existing["id"],)).fetchone():
            db.execute("INSERT INTO employees (company_id, name, role, email, user_id) VALUES (?, ?, ?, ?, ?)", (args.societe, args.nom, args.poste, args.email, existing["id"]))
        db.commit()
        db.close()
        print("Compte '" + args.username + "' MIS À JOUR (rôle " + args.role + ", nouveau mot de passe défini).")
        return
    if not db.execute("SELECT 1 FROM companies WHERE id = ?", (args.societe,)).fetchone():
        sys.exit("Erreur : aucune société avec l'id " + str(args.societe) + ".")
    salt, digest = hash_password(args.password)
    cursor = db.execute(
        "INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, ?)",
        (args.username, salt, digest, args.role),
    )
    db.execute(
        "INSERT INTO employees (company_id, name, role, email, user_id) VALUES (?, ?, ?, ?, ?)",
        (args.societe, args.nom, args.poste, args.email, cursor.lastrowid),
    )
    db.commit()
    db.close()
    print("Compte créé pour '" + args.username + "' (rôle " + args.role + " — employé : " + args.nom + ", société id " + str(args.societe) + ").")


if __name__ == "__main__":
    main()
