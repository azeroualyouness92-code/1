import hashlib
import html
import os
import secrets
import sqlite3
import time
from datetime import datetime, timedelta
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "portail.db")
HOST = "127.0.0.1"
PORT = 8000
SESSION_DURATION = 8 * 3600
STATUTS = ["À faire", "En cours", "Terminé"]

CSS = """
:root {
  --bg: #f6f4ef;
  --surface: #ffffff;
  --ink: #14171c;
  --muted: #6f6a5e;
  --border: #e8e4d9;
  --accent: #c9f24b;
  --green: #177a4c;
  --blue: #1d4ed8;
  --amber: #92600a;
}
* { box-sizing: border-box; }
body { margin: 0; font-family: Inter, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: var(--bg); color: var(--ink); -webkit-font-smoothing: antialiased; }
.wrap { max-width: 1140px; margin: 0 auto; padding: 0 24px; }
h1 { font-size: 44px; line-height: 1.05; letter-spacing: -0.03em; margin: 16px 0 14px; font-weight: 700; }
h2 { font-size: 20px; letter-spacing: -0.01em; margin: 0; font-weight: 650; }
a { color: inherit; }
.nav { position: sticky; top: 0; z-index: 10; background: rgba(246,244,239,.85); backdrop-filter: blur(10px); border-bottom: 1px solid var(--border); }
.nav-in { display: flex; align-items: center; justify-content: space-between; height: 64px; gap: 16px; }
.logo { display: flex; align-items: center; gap: 10px; font-weight: 700; text-decoration: none; font-size: 16px; letter-spacing: -0.01em; }
.logo-mark { display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 30px; border-radius: 9px; background: var(--ink); color: var(--accent); font-size: 12px; font-weight: 800; }
.nav-links { display: flex; gap: 22px; }
.nav-links a { text-decoration: none; color: var(--muted); font-size: 14px; font-weight: 500; }
.nav-links a:hover { color: var(--ink); }
.nav-right { display: flex; align-items: center; gap: 10px; }
.user { font-size: 13px; color: var(--muted); margin-right: 4px; }
.btn { display: inline-block; padding: 10px 18px; border-radius: 999px; font-size: 14px; font-weight: 600; text-decoration: none; cursor: pointer; border: 1px solid transparent; font-family: inherit; }
.btn-primary { background: var(--ink); color: #fff; }
.btn-primary:hover { background: #000; }
.btn-ghost { background: transparent; border-color: var(--border); color: var(--ink); }
.btn-ghost:hover { border-color: var(--ink); }
.btn-block { width: 100%; }
.hero { padding: 72px 0 40px; }
.eyebrow { display: inline-block; background: var(--accent); color: var(--ink); font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .08em; padding: 6px 14px; border-radius: 999px; }
.sub { font-size: 17px; color: var(--muted); max-width: 580px; line-height: 1.6; margin: 0; }
.hero-actions { display: flex; gap: 12px; margin-top: 26px; flex-wrap: wrap; }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 8px 0 28px; }
.stat { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 20px; }
.stat .num { font-size: 34px; font-weight: 700; letter-spacing: -0.02em; }
.stat .lbl { color: var(--muted); font-size: 13px; margin-top: 4px; font-weight: 500; }
.panel { background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 24px; margin-bottom: 28px; }
.panel-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
section#societes { margin-bottom: 40px; }
.filters { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 16px; align-items: center; }
select, input { padding: 10px 14px; border: 1px solid var(--border); border-radius: 999px; font-size: 14px; background: var(--surface); font-family: inherit; color: var(--ink); }
input:focus, select:focus { outline: 2px solid var(--accent); outline-offset: 1px; border-color: transparent; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th { text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: .07em; color: var(--muted); font-weight: 700; padding: 10px 12px; border-bottom: 1px solid var(--border); }
td { padding: 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
tbody tr:hover { background: #faf9f4; }
tbody tr:last-child td { border-bottom: none; }
.badge { display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; }
.todo { background: #f7ecd2; color: var(--amber); }
.doing { background: #e2e9fd; color: var(--blue); }
.done { background: #dcf2e3; color: var(--green); }
.muted { color: var(--muted); font-size: 13px; }
.error { color: #b42318; background: #fdecea; border: 1px solid #f5c6c0; padding: 10px 14px; border-radius: 12px; font-size: 14px; }
.companies { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.company { display: block; background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 20px; text-decoration: none; transition: transform .12s ease, border-color .12s ease; }
.company:hover { border-color: var(--ink); transform: translateY(-2px); }
.company .cname { font-weight: 650; font-size: 16px; margin-bottom: 4px; letter-spacing: -0.01em; }
.chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.chip { background: var(--bg); border: 1px solid var(--border); border-radius: 999px; padding: 5px 12px; font-size: 12px; font-weight: 600; color: var(--muted); }
.footer { border-top: 1px solid var(--border); margin-top: 48px; padding: 24px 0 40px; color: var(--muted); font-size: 13px; }
.login-wrap { min-height: calc(100vh - 140px); display: flex; align-items: center; }
.login-grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: 48px; align-items: center; width: 100%; padding: 48px 0; }
.login-hero h1 { font-size: 40px; }
.ticks { list-style: none; padding: 0; margin: 22px 0 0; display: flex; flex-direction: column; gap: 10px; color: var(--muted); font-size: 15px; }
.ticks li::before { content: "✓"; color: var(--green); font-weight: 800; margin-right: 10px; }
.login-card { background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 32px; box-shadow: 0 20px 50px rgba(20,23,28,.06); }
.login-card form { display: flex; flex-direction: column; gap: 14px; }
.login-card label { display: flex; flex-direction: column; gap: 6px; font-size: 13px; font-weight: 600; color: var(--muted); }
.login-card input { border-radius: 12px; }
.emp-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 28px; }
.emp { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 18px; }
.emp .ename { font-weight: 650; font-size: 15px; }
.emp .erole { color: var(--muted); font-size: 13px; margin-top: 2px; }
.emp .email { color: var(--muted); font-size: 13px; margin-top: 8px; word-break: break-all; }
.form-card { background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 28px; max-width: 560px; }
.form-card form { display: flex; flex-direction: column; gap: 14px; margin-top: 16px; }
.form-card label { display: flex; flex-direction: column; gap: 6px; font-size: 13px; font-weight: 600; color: var(--muted); }
.form-card input, .form-card select { border-radius: 12px; }
@media (max-width: 900px) {
  .stats, .companies, .emp-grid { grid-template-columns: repeat(2, 1fr); }
  .login-grid { grid-template-columns: 1fr; gap: 24px; }
  h1 { font-size: 32px; }
  .nav-links { display: none; }
}
"""


def esc(value):
    return html.escape("" if value is None else str(value))


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000)
    return salt, digest.hex()


def verify_password(password, salt, expected):
    _, digest = hash_password(password, salt)
    return secrets.compare_digest(digest, expected)


def day_offset(days):
    return (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin'
        );
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL REFERENCES companies(id),
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            email TEXT NOT NULL,
            user_id INTEGER REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL REFERENCES companies(id),
            employee_id INTEGER NOT NULL REFERENCES employees(id),
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'À faire',
            due_date TEXT,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            created_at INTEGER NOT NULL
        );
    """)
    columns = [row[1] for row in db.execute("PRAGMA table_info(employees)").fetchall()]
    if "user_id" not in columns:
        db.execute("ALTER TABLE employees ADD COLUMN user_id INTEGER")
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        salt, digest = hash_password("admin123")
        db.execute(
            "INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, 'admin')",
            ("admin", salt, digest),
        )
    if db.execute("SELECT COUNT(*) FROM companies").fetchone()[0] == 0:
        for name in ("Alpha Construction", "Beta Logistique", "Gamma Digital"):
            db.execute("INSERT INTO companies (name) VALUES (?)", (name,))
        db.executemany(
            "INSERT INTO employees (company_id, name, role, email) VALUES (?, ?, ?, ?)",
            [
                (1, "Nadia Benali", "Chef de projet", "nadia.benali@alpha.fr"),
                (1, "Karim Haddad", "Développeur", "karim.haddad@alpha.fr"),
                (2, "Sophie Martin", "Comptable", "sophie.martin@beta.fr"),
                (2, "Lucas Petit", "Commercial", "lucas.petit@beta.fr"),
                (3, "Inès Dubois", "Designer", "ines.dubois@gamma.fr"),
                (3, "Yanis Kaci", "Technicien", "yanis.kaci@gamma.fr"),
            ],
        )
        db.executemany(
            "INSERT INTO tasks (company_id, employee_id, title, description, status, due_date, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (1, 1, "Préparer le rapport mensuel", "Rapport d'avancement pour le client Durand", "Terminé", day_offset(-2), day_offset(-1)),
                (1, 1, "Commander du matériel", "Ciment et acier pour le chantier Nord", "En cours", day_offset(3), day_offset(0)),
                (1, 2, "Mettre à jour le site vitrine", "Ajouter la nouvelle section projets", "À faire", day_offset(7), day_offset(-4)),
                (1, 2, "Audit du code existant", "Rapport de qualité du projet legacy", "À faire", day_offset(12), day_offset(-1)),
                (2, 3, "Clôturer la comptabilité de juin", "", "Terminé", day_offset(-3), day_offset(-2)),
                (2, 3, "Relancer les clients en retard", "Factures impayées depuis plus de 30 jours", "En cours", day_offset(2), day_offset(0)),
                (2, 4, "Prospection nouveaux clients", "Cibler les PME de la région lyonnaise", "À faire", day_offset(10), day_offset(-1)),
                (2, 4, "Préparer la réunion commerciale", "Présentation du tarif 2025", "En cours", day_offset(1), day_offset(0)),
                (3, 5, "Maquette de la nouvelle appli mobile", "Version 2 de l'application client", "En cours", day_offset(5), day_offset(0)),
                (3, 5, "Refonte de la page d'accueil", "", "Terminé", day_offset(-1), day_offset(-2)),
                (3, 6, "Intervention réseau client Orly", "Panne internet sur le site du client", "Terminé", day_offset(-1), day_offset(0)),
                (3, 6, "Installer 12 postes de travail", "Nouveau open-space Gamma", "À faire", day_offset(6), day_offset(-2)),
            ],
        )
    db.commit()
    db.close()


def page(title, body, user=None):
    nav = ""
    if user is not None:
        add = ""
        if user["role"] == "admin":
            add = '<a class="btn btn-primary" href="/compte/nouveau">+ Ajouter un employé</a>'
        nav = (
            '<nav class="nav"><div class="wrap nav-in">'
            '<a class="logo" href="/"><span class="logo-mark">PG</span>Portail Groupe</a>'
            '<div class="nav-links"><a href="/">Tableau de bord</a><a href="/#societes">Sociétés</a></div>'
            '<div class="nav-right"><span class="user">' + esc(user["username"]) + "</span>" + add
            + '<a class="btn btn-ghost" href="/logout">Se déconnecter</a></div>'
            "</div></nav>"
        )
    footer = '<footer class="footer"><div class="wrap">Portail Groupe — suivi interne des sociétés et des employés · prototype</div></footer>'
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>" + esc(title) + " - Portail Groupe</title>\n"
        "<style>" + CSS + "</style>\n</head>\n<body>\n" + nav + "\n" + body + "\n" + footer + "\n</body>\n</html>"
    )


def login_html(error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    body = (
        '<main class="wrap login-wrap"><div class="login-grid">'
        '<div class="login-hero">'
        '<span class="eyebrow">Portail Groupe</span>'
        "<h1>Connectez-vous pour piloter toutes vos sociétés.</h1>"
        '<p class="sub">Un seul tableau de bord pour voir le travail de chaque société et de chaque employé : tâches, statuts, échéances.</p>'
        '<ul class="ticks">'
        "<li>Suivi des tâches en temps réel</li>"
        "<li>Filtres par société, employé et statut</li>"
        "<li>Compte dédié pour chaque employé</li>"
        "</ul>"
        "</div>"
        '<div class="login-card">' + err
        + '<form method="post" action="/login"><h2>Connexion</h2>'
        '<label>Nom d\'utilisateur<input type="text" name="username" required autofocus></label>'
        '<label>Mot de passe<input type="password" name="password" required></label>'
        '<button class="btn btn-primary btn-block" type="submit">Se connecter</button>'
        "</form></div></div></main>"
    )
    return page("Connexion", body)


def status_badge(status):
    cls = {"À faire": "todo", "En cours": "doing", "Terminé": "done"}.get(status, "todo")
    return '<span class="badge ' + cls + '">' + esc(status) + "</span>"


def task_row(t):
    desc = ""
    if t["description"]:
        desc = '<br><span class="muted">' + esc(t["description"]) + "</span>"
    return (
        "<tr><td>" + esc(t["company_name"]) + "</td><td>" + esc(t["employee_name"]) + "</td>"
        "<td><strong>" + esc(t["title"]) + "</strong>" + desc + "</td>"
        "<td>" + status_badge(t["status"]) + "</td>"
        "<td>" + esc(t["due_date"] or "—") + "</td>"
        "<td>" + esc(t["updated_at"]) + "</td></tr>"
    )


def filter_form(companies, employees, societe, employe, statut):
    def opts(items, label_all, selected):
        out = ['<option value="">' + label_all + "</option>"]
        for it in items:
            sel = " selected" if str(it["id"]) == selected else ""
            out.append('<option value="' + str(it["id"]) + '"' + sel + ">" + esc(it["name"]) + "</option>")
        return "".join(out)

    stat_opts = ['<option value="">Tous les statuts</option>']
    for s in STATUTS:
        sel = " selected" if s == statut else ""
        stat_opts.append('<option value="' + esc(s) + '"' + sel + ">" + esc(s) + "</option>")
    return (
        '<form class="filters" method="get" action="/">'
        '<select name="societe">' + opts(companies, "Toutes les sociétés", societe) + "</select>"
        '<select name="employe">' + opts(employees, "Tous les employés", employe) + "</select>"
        '<select name="statut">' + "".join(stat_opts) + "</select>"
        '<button class="btn btn-primary" type="submit">Filtrer</button>'
        '<a class="btn btn-ghost" href="/">Réinitialiser</a>'
        "</form>"
    )


def company_card(c, stats):
    n_emp, n_tasks, n_done = stats
    return (
        '<a class="company" href="/societe?id=' + str(c["id"]) + '">'
        '<div class="cname">' + esc(c["name"]) + "</div>"
        '<div class="chips"><span class="chip">' + str(n_emp) + " employés</span>"
        '<span class="chip">' + str(n_tasks) + " tâches</span>"
        '<span class="chip">' + str(n_done) + " terminées</span></div></a>"
    )


def dashboard_html(user, companies, employees, tasks, societe, employe, statut):
    filtered = [
        t for t in tasks
        if (not societe or str(t["company_id"]) == societe)
        and (not employe or str(t["employee_id"]) == employe)
        and (not statut or t["status"] == statut)
    ]
    done = sum(1 for t in tasks if t["status"] == "Terminé")
    cards = (
        '<div class="stats">'
        '<div class="stat"><div class="num">' + str(len(companies)) + '</div><div class="lbl">Sociétés</div></div>'
        '<div class="stat"><div class="num">' + str(len(employees)) + '</div><div class="lbl">Employés</div></div>'
        '<div class="stat"><div class="num">' + str(len(tasks)) + '</div><div class="lbl">Tâches suivies</div></div>'
        '<div class="stat"><div class="num">' + str(done) + '</div><div class="lbl">Tâches terminées</div></div>'
        "</div>"
    )
    form = filter_form(companies, employees, societe, employe, statut)
    if filtered:
        rows = "".join(task_row(t) for t in filtered)
    else:
        rows = '<tr><td colspan="6" class="muted">Aucune tâche ne correspond aux filtres.</td></tr>'
    stats = {}
    for c in companies:
        emps = [e for e in employees if e["company_id"] == c["id"]]
        tks = [t for t in tasks if t["company_id"] == c["id"]]
        stats[c["id"]] = (len(emps), len(tks), sum(1 for t in tks if t["status"] == "Terminé"))
    grid = "".join(company_card(c, stats[c["id"]]) for c in companies)
    body = (
        '<main class="wrap">'
        '<section class="hero">'
        '<span class="eyebrow">Tableau de bord</span>'
        "<h1>Tout le travail de vos sociétés,<br>en un seul endroit.</h1>"
        '<p class="sub">Suivez les tâches de chaque société et de chaque employé : statut, échéance et dernière mise à jour.</p>'
        '<div class="hero-actions">'
        '<a class="btn btn-primary" href="#societes">Voir les sociétés</a>'
        '<a class="btn btn-ghost" href="#activite">Voir l\'activité</a>'
        "</div></section>"
        + cards
        + '<section class="panel" id="activite"><div class="panel-head"><h2>Activité de toutes les sociétés</h2></div>' + form
        + "<table><thead><tr><th>Société</th><th>Employé</th><th>Tâche</th><th>Statut</th><th>Échéance</th><th>Dernière mise à jour</th></tr></thead>"
        + "<tbody>" + rows + "</tbody></table></section>"
        + '<section id="societes"><div class="panel-head"><h2>Vos sociétés</h2></div><div class="companies">' + grid + "</div></section>"
        "</main>"
    )
    return page("Tableau de bord", body, user)


def company_html(user, company, employees, tasks):
    done = sum(1 for t in tasks if t["status"] == "Terminé")
    emp_cards = []
    for e in employees:
        open_count = sum(1 for t in tasks if t["employee_id"] == e["id"] and t["status"] != "Terminé")
        emp_cards.append(
            '<div class="emp"><div class="ename">' + esc(e["name"]) + '</div>'
            '<div class="erole">' + esc(e["role"]) + '</div>'
            '<div class="email">' + esc(e["email"]) + '</div>'
            '<div class="chips"><span class="chip">' + str(open_count) + " tâche(s) en cours</span></div></div>"
        )
    if not emp_cards:
        emp_cards = ['<p class="muted">Aucun employé.</p>']
    task_rows = []
    for t in tasks:
        task_rows.append(
            "<tr><td>" + esc(t["employee_name"]) + "</td><td><strong>" + esc(t["title"]) + "</strong></td>"
            "<td>" + status_badge(t["status"]) + "</td><td>" + esc(t["due_date"] or "—") + "</td><td>" + esc(t["updated_at"]) + "</td></tr>"
        )
    if not task_rows:
        task_rows = ['<tr><td colspan="5" class="muted">Aucune tâche.</td></tr>']
    body = (
        '<main class="wrap">'
        '<section class="hero">'
        '<div><a class="btn btn-ghost" href="/">← Tableau de bord</a></div>'
        '<span class="eyebrow">Société</span>'
        "<h1>" + esc(company["name"]) + "</h1>"
        '<div class="chips"><span class="chip">' + str(len(employees)) + " employés</span>"
        '<span class="chip">' + str(len(tasks)) + " tâches</span>"
        '<span class="chip">' + str(done) + " terminées</span></div>"
        "</section>"
        '<div class="panel-head"><h2>Employés</h2></div>'
        '<div class="emp-grid">' + "".join(emp_cards) + "</div>"
        + '<section class="panel"><div class="panel-head"><h2>Travail effectué</h2></div><table><thead><tr><th>Employé</th><th>Tâche</th><th>Statut</th><th>Échéance</th><th>Dernière mise à jour</th></tr></thead><tbody>'
        + "".join(task_rows) + "</tbody></table></section>"
        "</main>"
    )
    return page(company["name"], body, user)


def compte_form_html(user, companies, error="", values=None):
    values = values or {}

    def val(name):
        return esc(values.get(name, [""])[0])

    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    options = []
    for c in companies:
        selected = " selected" if str(c["id"]) == values.get("societe", [""])[0] else ""
        options.append('<option value="' + str(c["id"]) + '"' + selected + ">" + esc(c["name"]) + "</option>")
    body = (
        '<main class="wrap">'
        '<section class="hero" style="padding:48px 0 24px">'
        '<span class="eyebrow">Administration</span>'
        "<h1>Ajouter un employé</h1>"
        '<p class="sub">Crée la fiche employé et son compte de connexion (rôle : employé). Le mot de passe est stocké haché, jamais en clair.</p>'
        '<div style="margin-top:18px"><a class="btn btn-ghost" href="/">← Tableau de bord</a></div>'
        "</section>"
        '<div class="form-card">' + err
        + '<form method="post" action="/compte/nouveau">'
        '<label>Société *<select name="societe">' + "".join(options) + "</select></label>"
        '<label>Nom complet *<input type="text" name="nom" value="' + val("nom") + '" required></label>'
        '<label>Poste<input type="text" name="poste" value="' + val("poste") + '"></label>'
        '<label>Email<input type="email" name="email" value="' + val("email") + '"></label>'
        '<label>Nom d\'utilisateur *<input type="text" name="username" value="' + val("username") + '" required></label>'
        '<label>Mot de passe *<input type="password" name="password" required></label>'
        '<button class="btn btn-primary btn-block" type="submit">Créer le compte</button>'
        "</form></div></main>"
    )
    return page("Ajouter un employé", body, user)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_html(self, content, status=200, extra_headers=None):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for key, value in extra_headers or []:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location, extra_headers=None):
        self.send_response(302)
        self.send_header("Location", location)
        for key, value in extra_headers or []:
            self.send_header(key, value)
        self.end_headers()

    def get_session_token(self):
        cookie = SimpleCookie(self.headers.get("Cookie") or "")
        morsel = cookie.get("session")
        return morsel.value if morsel else None

    def current_user(self):
        token = self.get_session_token()
        if not token:
            return None
        db = get_db()
        row = db.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ? AND s.created_at > ?",
            (token, int(time.time()) - SESSION_DURATION),
        ).fetchone()
        db.close()
        return row

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == "/login":
            if self.current_user() is not None:
                return self.redirect("/")
            return self.send_html(login_html())
        if path == "/logout":
            token = self.get_session_token()
            if token:
                db = get_db()
                db.execute("DELETE FROM sessions WHERE token = ?", (token,))
                db.commit()
                db.close()
            return self.redirect("/login", [("Set-Cookie", "session=; HttpOnly; Path=/; Max-Age=0")])
        user = self.current_user()
        if user is None:
            return self.redirect("/login")
        if path == "/":
            return self.render_dashboard(user, query)
        if path == "/societe":
            return self.render_company(user, query)
        if path == "/compte/nouveau":
            return self.render_new_account(user)
        self.send_html(page("Introuvable", '<main class="wrap"><section class="hero"><h1>Page introuvable</h1></section></main>', user), status=404)

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body = parse_qs(self.rfile.read(length).decode("utf-8"))
        if parsed.path == "/compte/nouveau":
            user = self.current_user()
            if user is None:
                return self.redirect("/login")
            if user["role"] != "admin":
                return self.send_html(page("Interdit", '<main class="wrap"><section class="hero"><h1>Réservé à l\'administrateur</h1></section></main>', user), status=403)
            return self.create_account(user, body)
        if parsed.path != "/login":
            return self.redirect("/login")
        username = body.get("username", [""])[0].strip()
        password = body.get("password", [""])[0]
        db = get_db()
        db.execute("DELETE FROM sessions WHERE created_at < ?", (int(time.time()) - SESSION_DURATION,))
        row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        ok = row is not None and verify_password(password, row["salt"], row["password_hash"])
        if not ok:
            db.close()
            return self.send_html(login_html("Identifiants incorrects."), status=401)
        token = secrets.token_hex(32)
        db.execute(
            "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
            (token, row["id"], int(time.time())),
        )
        db.commit()
        db.close()
        self.redirect("/", [("Set-Cookie", "session=" + token + "; HttpOnly; Path=/; SameSite=Lax")])

    def render_dashboard(self, user, query):
        societe = query.get("societe", [""])[0]
        employe = query.get("employe", [""])[0]
        statut = query.get("statut", [""])[0]
        db = get_db()
        companies = db.execute("SELECT * FROM companies ORDER BY name").fetchall()
        employees = db.execute("SELECT * FROM employees ORDER BY name").fetchall()
        tasks = db.execute(
            "SELECT t.*, c.name AS company_name, e.name AS employee_name "
            "FROM tasks t JOIN companies c ON c.id = t.company_id JOIN employees e ON e.id = t.employee_id "
            "ORDER BY t.updated_at DESC, t.id DESC"
        ).fetchall()
        db.close()
        self.send_html(dashboard_html(user, companies, employees, tasks, societe, employe, statut))

    def render_company(self, user, query):
        cid = query.get("id", [""])[0]
        db = get_db()
        company = db.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
        if company is None:
            db.close()
            return self.send_html(page("Introuvable", '<main class="wrap"><section class="hero"><h1>Société introuvable</h1></section></main>', user), status=404)
        employees = db.execute("SELECT * FROM employees WHERE company_id = ? ORDER BY name", (cid,)).fetchall()
        tasks = db.execute(
            "SELECT t.*, e.name AS employee_name FROM tasks t JOIN employees e ON e.id = t.employee_id "
            "WHERE t.company_id = ? ORDER BY t.updated_at DESC, t.id DESC",
            (cid,),
        ).fetchall()
        db.close()
        self.send_html(company_html(user, company, employees, tasks))

    def render_new_account(self, user):
        if user["role"] != "admin":
            return self.send_html(page("Interdit", '<main class="wrap"><section class="hero"><h1>Réservé à l\'administrateur</h1></section></main>', user), status=403)
        db = get_db()
        companies = db.execute("SELECT * FROM companies ORDER BY name").fetchall()
        db.close()
        self.send_html(compte_form_html(user, companies))

    def create_account(self, user, body):
        username = body.get("username", [""])[0].strip()
        password = body.get("password", [""])[0]
        nom = body.get("nom", [""])[0].strip()
        poste = body.get("poste", [""])[0].strip()
        email = body.get("email", [""])[0].strip()
        societe = body.get("societe", [""])[0]
        db = get_db()
        companies = db.execute("SELECT * FROM companies ORDER BY name").fetchall()

        def fail(message):
            db.close()
            self.send_html(compte_form_html(user, companies, message, body), status=400)

        if not username or not password or not nom or not societe:
            return fail("Les champs marqués d'un * sont obligatoires.")
        if db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            return fail("Ce nom d'utilisateur est déjà pris.")
        if not db.execute("SELECT 1 FROM companies WHERE id = ?", (societe,)).fetchone():
            return fail("Société inconnue.")
        salt, digest = hash_password(password)
        cursor = db.execute(
            "INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, 'employe')",
            (username, salt, digest),
        )
        db.execute(
            "INSERT INTO employees (company_id, name, role, email, user_id) VALUES (?, ?, ?, ?, ?)",
            (societe, nom, poste, email, cursor.lastrowid),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe)


def main():
    init_db()
    server = HTTPServer((HOST, PORT), Handler)
    print("Portail Groupe disponible sur http://" + HOST + ":" + str(PORT) + "  (Ctrl+C pour arrêter)")
    server.serve_forever()


if __name__ == "__main__":
    main()
