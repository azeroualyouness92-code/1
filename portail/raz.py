"""Mise à zéro de la plateforme : supprime TOUTES les données (sociétés, employés,
clients, tâches, missions, factures, documents, écritures, imports, KPI, sessions)
sauf le compte admin et le plan comptable. Les fichiers uploadés sont supprimés.

Usage :  python3 raz.py --yes
"""

import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import get_db, UPLOAD_DIR, IMPORT_DIR

TABLES = ["entry_lines", "entries", "import_lines", "import_batches", "tasks", "missions", "objectives", "invoices", "kpi_monthly", "documents", "clients", "employees", "companies", "sessions"]


def main():
    parser = argparse.ArgumentParser(description="Remet la plateforme à zéro (garde le compte admin + le plan comptable)")
    parser.add_argument("--yes", action="store_true", help="confirme la suppression définitive")
    args = parser.parse_args()
    if not args.yes:
        sys.exit("Ajoutez --yes pour confirmer la mise à zéro.")
    db = get_db()
    for t in TABLES:
        db.execute("DELETE FROM " + t)
    db.execute("DELETE FROM users WHERE role != 'admin'")
    db.commit()
    n_users = db.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
    db.close()
    for f in glob.glob(os.path.join(UPLOAD_DIR, "*")):
        if os.path.isfile(f):
            os.remove(f)
    for f in glob.glob(os.path.join(IMPORT_DIR, "*")):
        if os.path.isfile(f) and not f.endswith("LISEZMOI.txt"):
            os.remove(f)
    print("Plateforme remise à zéro : toutes les données supprimées, fichiers uploadés effacés.")
    print("Il reste %d compte (admin) + le plan comptable. Redémarrez l'app : le guide de démarrage s'affiche." % n_users)


if __name__ == "__main__":
    main()
