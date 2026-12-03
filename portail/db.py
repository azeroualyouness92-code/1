import hashlib
import os
import secrets
import sqlite3
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "portail.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
IMPORT_DIR = os.path.join(BASE_DIR, "imports")
SCHEMA_VERSION = 4

STATUTS_TACHES = ["À faire", "En cours", "Terminé"]
STATUTS_FACTURES = ["brouillon", "à venir", "émise", "payée", "impayée"]
STATUTS_MISSIONS = ["préparation", "en cours", "en pause", "terminée"]
CATEGORIES_JURIDIQUES = ["Statuts", "RC / ICE / TP", "Contrat", "Acte notarié", "Contentieux", "Social (CNSS…)", "Fiscal", "Autre"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    salt TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'employe'
);
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    secteur TEXT NOT NULL DEFAULT '',
    ville TEXT NOT NULL DEFAULT '',
    ice TEXT NOT NULL DEFAULT '',
    is_mother INTEGER NOT NULL DEFAULT 0,
    objectif_ca REAL NOT NULL DEFAULT 0,
    forme_juridique TEXT NOT NULL DEFAULT '',
    capital REAL NOT NULL DEFAULT 0,
    rc TEXT NOT NULL DEFAULT '',
    nif TEXT NOT NULL DEFAULT '',
    cnss TEXT NOT NULL DEFAULT '',
    patente TEXT NOT NULL DEFAULT '',
    date_creation TEXT NOT NULL DEFAULT '',
    adresse TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    telephone TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    site_web TEXT NOT NULL DEFAULT '',
    banque TEXT NOT NULL DEFAULT '',
    agence TEXT NOT NULL DEFAULT '',
    rib TEXT NOT NULL DEFAULT '',
    statut TEXT NOT NULL DEFAULT 'active',
    description TEXT NOT NULL DEFAULT '',
    couleur TEXT NOT NULL DEFAULT '',
    logo TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS accounts (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    classe TEXT NOT NULL DEFAULT '',
    type TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    date TEXT NOT NULL,
    journal TEXT NOT NULL DEFAULT 'OD',
    piece TEXT NOT NULL DEFAULT '',
    label TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT 'manuel',
    invoice_id INTEGER REFERENCES invoices(id),
    batch_id INTEGER,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS entry_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL REFERENCES entries(id),
    account_code TEXT NOT NULL REFERENCES accounts(code),
    debit REAL NOT NULL DEFAULT 0,
    credit REAL NOT NULL DEFAULT 0,
    label TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS import_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    fmt TEXT NOT NULL DEFAULT '',
    nb_lignes INTEGER NOT NULL DEFAULT 0,
    nb_pieces INTEGER NOT NULL DEFAULT 0,
    erreurs TEXT NOT NULL DEFAULT '',
    statut TEXT NOT NULL DEFAULT 'en attente',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS import_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL REFERENCES import_batches(id),
    line_no INTEGER NOT NULL,
    journal TEXT NOT NULL DEFAULT '',
    piece TEXT NOT NULL DEFAULT '',
    compte TEXT NOT NULL DEFAULT '',
    libelle TEXT NOT NULL DEFAULT '',
    montant REAL NOT NULL DEFAULT 0,
    sens TEXT NOT NULL DEFAULT '',
    date TEXT NOT NULL DEFAULT '',
    echeance TEXT NOT NULL DEFAULT '',
    societe TEXT NOT NULL DEFAULT '',
    erreur TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    email TEXT NOT NULL,
    user_id INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    name TEXT NOT NULL,
    contact TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS objectives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    label TEXT NOT NULL,
    target REAL NOT NULL DEFAULT 0,
    deadline TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS missions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    client_id INTEGER REFERENCES clients(id),
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    date_debut TEXT,
    date_fin TEXT,
    budget REAL NOT NULL DEFAULT 0,
    statut TEXT NOT NULL DEFAULT 'préparation',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    objective_id INTEGER REFERENCES objectives(id),
    mission_id INTEGER REFERENCES missions(id),
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'À faire',
    due_date TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    type TEXT NOT NULL DEFAULT 'recue',
    numero TEXT NOT NULL DEFAULT '',
    date TEXT NOT NULL DEFAULT '',
    echeance TEXT NOT NULL DEFAULT '',
    fournisseur TEXT NOT NULL DEFAULT '',
    prestation TEXT NOT NULL DEFAULT '',
    ht REAL NOT NULL DEFAULT 0,
    tva REAL NOT NULL DEFAULT 0,
    ttc REAL NOT NULL DEFAULT 0,
    statut TEXT NOT NULL DEFAULT 'brouillon',
    document_id INTEGER REFERENCES documents(id),
    ocr_text TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS kpi_monthly (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id),
    month TEXT NOT NULL,
    ca REAL NOT NULL DEFAULT 0,
    depenses REAL NOT NULL DEFAULT 0,
    tasks_total INTEGER NOT NULL DEFAULT 0,
    tasks_done INTEGER NOT NULL DEFAULT 0,
    UNIQUE(company_id, month)
);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER REFERENCES companies(id),
    name TEXT NOT NULL,
    stored_name TEXT NOT NULL,
    mime TEXT NOT NULL DEFAULT 'application/octet-stream',
    size INTEGER NOT NULL DEFAULT 0,
    uploaded_by TEXT NOT NULL DEFAULT '',
    uploaded_at TEXT NOT NULL,
    categorie TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at INTEGER NOT NULL
);
"""

ALL_TABLES = ["sessions", "import_lines", "import_batches", "entry_lines", "entries", "accounts", "missions", "invoices", "kpi_monthly", "documents", "tasks", "objectives", "clients", "employees", "companies", "users", "meta"]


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


def month_day(offset=0):
    import calendar as _cal
    d = datetime.now()
    ndays = _cal.monthrange(d.year, d.month)[1]
    day = min(max(1, d.day + offset), ndays)
    return "%04d-%02d-%02d" % (d.year, d.month, day)


def month_str(offset=0):
    d = datetime.now()
    y, m = d.year, d.month + offset
    while m <= 0:
        m += 12
        y -= 1
    while m > 12:
        m -= 12
        y += 1
    return "%04d-%02d" % (y, m)


def month_label(m):
    y, mm = m.split("-")
    return "%s/%s" % (mm, y)


COMPANY_COLUMNS_V3 = ["forme_juridique", "rc", "nif", "cnss", "patente", "date_creation", "adresse", "region", "telephone", "email", "site_web", "banque", "agence", "rib", "statut", "description", "couleur", "logo"]


def init_db():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    db = get_db()
    db.executescript(SCHEMA)
    row = db.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    version = int(row["value"]) if row else 0
    if version < 2:
        db.execute("PRAGMA foreign_keys = OFF")
        for table in ALL_TABLES:
            db.execute("DROP TABLE IF EXISTS " + table)
        db.executescript(SCHEMA)
        db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
        seed(db)
        from compta import rebuild_from_invoices, seed_accounts

        seed_accounts(db)
        rebuild_from_invoices(db)
        db.commit()
        db.close()
        return
    if version < 3:
        cols = [r[1] for r in db.execute("PRAGMA table_info(companies)").fetchall()]
        for col in COMPANY_COLUMNS_V3:
            if col not in cols:
                db.execute("ALTER TABLE companies ADD COLUMN " + col + " TEXT NOT NULL DEFAULT ''")
        if "capital" not in cols:
            db.execute("ALTER TABLE companies ADD COLUMN capital REAL NOT NULL DEFAULT 0")
        db.execute("UPDATE companies SET statut = 'active' WHERE statut = ''")
        db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', '3')")
        db.commit()
    if version < 4:
        cols = [r[1] for r in db.execute("PRAGMA table_info(tasks)").fetchall()]
        if "mission_id" not in cols:
            db.execute("ALTER TABLE tasks ADD COLUMN mission_id INTEGER REFERENCES missions(id)")
        cols = [r[1] for r in db.execute("PRAGMA table_info(documents)").fetchall()]
        if "categorie" not in cols:
            db.execute("ALTER TABLE documents ADD COLUMN categorie TEXT NOT NULL DEFAULT ''")
        db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', '4')")
        db.commit()
    from compta import rebuild_from_invoices, seed_accounts

    seed_accounts(db)
    if not db.execute("SELECT COUNT(*) AS n FROM entries").fetchone()["n"]:
        rebuild_from_invoices(db)
    db.commit()
    db.close()


FILIALES = [
    ("AZER Travaux", "BTP & construction", "Casablanca", 900000),
    ("AZER Digital", "Digital & IT", "Rabat", 750000),
    ("AZER Logistique", "Logistique", "Tanger", 800000),
    ("AZER Immobilier", "Immobilier", "Marrakech", 650000),
    ("AZER RH & Formation", "Ressources humaines", "Fès", 400000),
    ("AZER Import-Export", "Import / Export", "Casablanca", 1000000),
    ("AZER Agroalimentaire", "Agroalimentaire", "Agadir", 550000),
    ("AZER Énergie", "Énergies renouvelables", "Oujda", 600000),
    ("AZER Santé", "Santé & bien-être", "Kénitra", 450000),
    ("AZER Éducation", "Éducation & e-learning", "Salé", 350000),
    ("AZER Restauration", "Restauration", "Rabat", 300000),
    ("AZER Transport", "Transport", "Tanger", 500000),
    ("AZER Marketing", "Marketing & communication", "Casablanca", 420000),
    ("AZER Sécurité", "Sécurité & gardiennage", "Marrakech", 380000),
]

EMP_PRENOMS = ["Youssef Alaoui", "Sara Bennis", "Omar Fassi", "Lina Chraibi", "Karim Haddad", "Nadia Benali", "Anas Tazi", "Salma Idrissi", "Reda Mansouri", "Imane Zahra", "Mehdi Kettani", "Houda Berrada", "Amine Saidi", "Noura El Fassi", "Walid Amrani"]
EMP_POSTES = ["Directeur", "Chef de projet", "Commercial", "Comptable", "Technicien", "Designer"]
CLIENT_POOL = ["Atlas Holding SARL", "Medina Retail SA", "Sahara Foods SARL", "TechNova Maroc", "Atlas Immobilier", "GreenEnergy SARL", "PharmaPlus", "CityTrans SA", "AgriSud Coop", "EduTech Academy", "Royal Catering", "LogiPro SARL", "Buzz Media", "SecureNet SARL"]
FOURNISSEURS = ["ATLAS BUREAUTIQUE SARL", "INWI Business", "Maroc Telecom Entreprises", "OCP Fournitures", "SNTL Transport", "RAM Cargo", "Wafa Assurance", "AXA Assurances Maroc", "TotalEnergies Maroc", "Managem Supply"]
TASK_POOL = [
    ("Préparer le rapport mensuel", "Rapport d'activité pour la société mère"),
    ("Relancer le client en retard", "Facture impayée depuis plus de 30 jours"),
    ("Préparer la réunion commerciale", "Présentation des objectifs du trimestre"),
    ("Mettre à jour le catalogue produits", "Nouveau tarif 2026"),
    ("Contrôler les stocks", "Inventaire mensuel"),
    ("Finaliser le contrat fournisseur", "Négociation des conditions 2026"),
    ("Préparer l'audit interne", "Dossier pour le commissaire aux comptes"),
    ("Recruter 2 profils", "Fiches de poste à valider"),
]


def seed(db):
    """Plateforme VIERGE : seul le compte admin existe au démarrage.
    L'utilisateur ajoute ses sociétés une par une (formulaire du tableau de bord).
    Les données de démonstration restent disponibles via seed_demo() (tests)."""
    salt, digest = hash_password("admin123")
    db.execute("INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, 'admin')", ("admin", salt, digest))


def seed_demo(db):
    """Données de démonstration (NON chargées au démarrage) — utilisée par les tests.
    Ne fait rien si des sociétés existent déjà (sécurité : jamais sur une vraie base)."""
    if db.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"]:
        return
    salt, digest = hash_password("admin123")
    db.execute("INSERT OR IGNORE INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, 'admin')", ("admin", salt, digest))
    db.execute(
        "INSERT INTO companies (name, secteur, ville, ice, is_mother, objectif_ca) VALUES (?, ?, ?, ?, 1, ?)",
        ("AZER ADVISERS (Société mère)", "Conseil de gestion & accompagnement", "Kénitra", "003378527000026", 2000000),
    )
    for name, secteur, ville, obj in FILIALES:
        db.execute("INSERT INTO companies (name, secteur, ville, ice, is_mother, objectif_ca) VALUES (?, ?, ?, '', 0, ?)", (name, secteur, ville, obj))
    employee_ids = {}
    for cid in range(2, 16):
        for k in range(2):
            idx = (cid - 2) * 2 + k
            db.execute(
                "INSERT INTO employees (company_id, name, role, email, user_id) VALUES (?, ?, ?, ?, NULL)",
                (cid, EMP_PRENOMS[idx % len(EMP_PRENOMS)], EMP_POSTES[(cid + k) % len(EMP_POSTES)], "contact@%s.ma" % FILIALES[cid - 2][0].split()[-1].lower()),
            )
            employee_ids[(cid, k)] = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    for username, password, cid in (("resp_travaux", "Travaux2025!", 2), ("resp_digital", "Digital2025!", 3)):
        salt, digest = hash_password(password)
        cur = db.execute("INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, 'responsable')", (username, salt, digest))
        db.execute("UPDATE employees SET user_id = ? WHERE company_id = ? AND id = ?", (cur.lastrowid, cid, employee_ids[(cid, 0)]))
    for cid in range(2, 16):
        for k in range(2):
            db.execute(
                "INSERT INTO clients (company_id, name, contact, email, phone) VALUES (?, ?, ?, ?, ?)",
                (cid, CLIENT_POOL[(cid * 2 + k) % len(CLIENT_POOL)], "M. Contact", "contact@client.ma", "+212 6 00 00 00 00"),
            )
    obj_ids = {}
    for cid in range(2, 16):
        company = db.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
        cur = db.execute(
            "INSERT INTO objectives (company_id, label, target, deadline, created_at) VALUES (?, ?, ?, ?, ?)",
            (cid, "Objectif CA mensuel", company["objectif_ca"], month_day(30), month_day(0)),
        )
        obj_ids[cid] = cur.lastrowid
        if cid % 3 == 0:
            cur = db.execute(
                "INSERT INTO objectives (company_id, label, target, deadline, created_at) VALUES (?, ?, ?, ?, ?)",
                (cid, "Livrer le projet en cours", 10, month_day(45), month_day(0)),
            )
            obj_ids[(cid, "projet")] = cur.lastrowid
    today = month_day(0)
    for cid in range(2, 16):
        for k in range(3):
            title, desc = TASK_POOL[(cid + k) % len(TASK_POOL)]
            status = STATUTS_TACHES[(cid + k) % 3]
            due = month_day((k - 1) * 4 - 1)
            obj_ref = obj_ids[cid] if k == 0 else (obj_ids.get((cid, "projet")) if (cid % 3 == 0 and k == 1) else None)
            db.execute(
                "INSERT INTO tasks (company_id, employee_id, objective_id, title, description, status, due_date, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (cid, employee_ids[(cid, k % 2)], obj_ref, title, desc, status, due, month_day(-1)),
            )
    months = [month_str(-2), month_str(-1), month_str(0)]
    for cid in range(1, 16):
        base = 200000 + cid * 37000
        for i, m in enumerate(months):
            ca = base + i * 45000 + cid * 1000
            dep = ca * (0.62 + (cid % 5) * 0.03)
            db.execute(
                "INSERT INTO kpi_monthly (company_id, month, ca, depenses, tasks_total, tasks_done) VALUES (?, ?, ?, ?, 3, ?)",
                (cid, m, ca, dep, 1 + (cid + i) % 3),
            )
    for cid in range(2, 16):
        for k in range(2):
            f = FOURNISSEURS[(cid + k) % len(FOURNISSEURS)]
            ht = 5000 + cid * 700 + k * 1300
            tva = round(ht * 0.20, 2)
            statut = "impayée" if (cid == 4 and k == 1) else "payée"
            echeance = month_day(-5) if statut == "impayée" else month_day(10)
            db.execute(
                "INSERT INTO invoices (company_id, type, numero, date, echeance, fournisseur, prestation, ht, tva, ttc, statut, document_id, ocr_text, created_at) VALUES (?, 'recue', ?, ?, ?, ?, 'Fourniture / prestation', ?, ?, ?, ?, NULL, '', ?)",
                (cid, "F-2025-%04d" % (cid * 10 + k), month_day(-20 + k * 8), echeance, f, ht, tva, round(ht + tva, 2), statut, month_day(-20 + k * 8)),
            )
        ht = 25000 + cid * 500
        tva = round(ht * 0.20, 2)
        db.execute(
            "INSERT INTO invoices (company_id, type, numero, date, echeance, fournisseur, prestation, ht, tva, ttc, statut, document_id, ocr_text, created_at) VALUES (?, 'emise', ?, ?, ?, 'AZER ADVISERS (mère)', ?, ?, ?, ?, 'payée', NULL, '', ?)",
            (cid, "AZ-%s-%03d" % (month_str(-1), cid), month_str(-1) + "-10", month_day(5), "Prestation de conseil & accompagnement — %s" % month_label(month_str(-1)), ht, tva, round(ht + tva, 2), month_day(-25)),
        )
        ht = 18000 + cid * 300
        tva = round(ht * 0.20, 2)
        db.execute(
            "INSERT INTO invoices (company_id, type, numero, date, echeance, fournisseur, prestation, ht, tva, ttc, statut, document_id, ocr_text, created_at) VALUES (?, 'emise', ?, ?, ?, 'AZER ADVISERS (mère)', ?, ?, ?, ?, 'impayée', NULL, '', ?)",
            (cid, "AZ-%s-%03d" % (month_str(0), cid), month_day(-3), month_day(27), "Prestation de conseil & accompagnement — %s" % month_label(month_str(0)), ht, tva, round(ht + tva, 2), month_day(-3)),
        )
        db.execute(
            "INSERT INTO invoices (company_id, type, numero, date, echeance, fournisseur, prestation, ht, tva, ttc, statut, document_id, ocr_text, created_at) VALUES (?, 'emise', ?, '', ?, 'AZER ADVISERS (mère)', ?, 20000, 0, ?, 'à venir', NULL, '', ?)",
            (cid, "AZ-%s-%03d" % (month_str(1), cid), month_str(1) + "-15", "Prestation de conseil & accompagnement — %s (prévue)" % month_label(month_str(1)), 20000.0, today),
        )
    db.execute(
        "INSERT INTO invoices (company_id, type, numero, date, echeance, fournisseur, prestation, ht, tva, ttc, statut, document_id, ocr_text, created_at) VALUES (2, 'emise', 'AZ-PONCT-001', ?, ?, 'AZER ADVISERS (mère)', 'Audit ponctuel — accompagnement Q3', 45000, 9000, 54000, 'émise', NULL, '', ?)",
        (month_day(-8), month_day(22), month_day(-8)),
    )
    from ocr import make_demo_invoice_pdf, INVOICE_SAMPLE_TEXT

    demo_pdf = os.path.join(UPLOAD_DIR, "demo_facture_atlas.pdf")
    make_demo_invoice_pdf(demo_pdf)
    with open(demo_pdf, "rb") as fh:
        demo_size = len(fh.read())
    cur = db.execute(
        "INSERT INTO documents (company_id, name, stored_name, mime, size, uploaded_by, uploaded_at) VALUES (2, ?, 'demo_facture_atlas.pdf', 'application/pdf', ?, 'admin', ?)",
        ("Facture_ATLAS_2025-0147.pdf", demo_size, month_day(-10)),
    )
    doc_id = cur.lastrowid
    db.execute(
        "UPDATE invoices SET document_id = ?, ocr_text = ? WHERE company_id = 2 AND type = 'recue' AND numero = 'F-2025-0020'",
        (doc_id, INVOICE_SAMPLE_TEXT),
    )
    for name, content in (
        ("Contrat-cadre-groupe.txt", "Contrat cadre AZER ADVISERS — prestations de conseil et d'accompagnement facturées aux filiales (démo).\n"),
        ("Procedure-interne.txt", "Procédure interne : saisie des KPI mensuels, import des factures (OCR), suivi des objectifs (démo).\n"),
    ):
        stored = "demo_" + name
        with open(os.path.join(UPLOAD_DIR, stored), "w", encoding="utf-8") as fh:
            fh.write(content)
        db.execute(
            "INSERT INTO documents (company_id, name, stored_name, mime, size, uploaded_by, uploaded_at) VALUES (NULL, ?, ?, 'text/plain', ?, 'admin', ?)",
            (name, stored, len(content.encode("utf-8")), month_day(-5)),
        )
    seed_missions_demo(db)


def seed_missions_demo(db):
    if db.execute("SELECT COUNT(*) AS n FROM missions").fetchone()["n"]:
        return
    demo = [
        (1, "Coordination groupe — bilan mensuel", None, month_day(-25), month_day(5), 0, "en cours"),
        (2, "Accompagnement stratégique Q4", 0, month_day(-20), month_day(25), 180000, "en cours"),
        (2, "Audit interne & procédures", 1, month_day(-10), month_day(40), 60000, "en cours"),
        (3, "Refonte site web & identité", 0, month_day(-15), month_day(20), 95000, "en cours"),
        (3, "Campagne marketing digitale", 1, month_day(2), month_day(45), 70000, "préparation"),
        (4, "Étude logistique Tanger", 0, month_day(-30), month_day(10), 120000, "en cours"),
        (5, "Dossier RH & recrutement", 0, month_day(-5), month_day(30), 45000, "préparation"),
    ]
    for cid, title, client_off, d0, d1, budget, statut in demo:
        client_id = None
        if client_off is not None:
            row = db.execute("SELECT id FROM clients WHERE company_id = ? ORDER BY id LIMIT 1 OFFSET ?", (cid, client_off)).fetchone()
            client_id = row["id"] if row else None
        cur = db.execute(
            "INSERT INTO missions (company_id, client_id, title, description, date_debut, date_fin, budget, statut, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cid, client_id, title, "Mission de démonstration — à remplacer par vos vraies missions.", d0, d1, budget, statut, month_day(0)),
        )
        mid = cur.lastrowid
        emp = db.execute("SELECT id FROM employees WHERE company_id = ? ORDER BY id LIMIT 1", (cid,)).fetchone()
        emp_id = emp["id"] if emp else 1
        for t, due, st in (("Livrable 1 — cadrage", month_day(-2), "Terminé"), ("Livrable 2 — exécution", month_day(12), "En cours"), ("Clôture & rapport final", month_day(24), "À faire")):
            db.execute(
                "INSERT INTO tasks (company_id, employee_id, objective_id, mission_id, title, description, status, due_date, updated_at) VALUES (?, ?, NULL, ?, ?, '', ?, ?, ?)",
                (cid, emp_id, mid, t, st, due, month_day(0)),
            )
    for cid, cat, fname, content in (
        (1, "Statuts", "Statuts_AZER_ADVISERS.txt", "STATUTS — AZER ADVISERS SARL AU, Kénitra (document de démonstration, remplacer par les statuts signés).\n"),
        (1, "RC / ICE / TP", "Attestation_RC_ICE_TP_AZER.txt", "RC Kénitra · ICE 003378527000026 · NIF 54020081 · TP 20118127 (démonstration).\n"),
        (2, "Contrat", "Contrat_mission_type.txt", "Contrat de mission type — AZER Travaux (démonstration).\n"),
        (2, "RC / ICE / TP", "Attestation_RC_ICE_TP_Travaux.txt", "Attestation RC/ICE/TP — AZER Travaux (démonstration).\n"),
        (3, "Statuts", "Statuts_AZER_Digital.txt", "STATUTS — AZER Digital (démonstration).\n"),
    ):
        stored = "demo_jur_" + secrets.token_hex(8) + ".txt"
        with open(os.path.join(UPLOAD_DIR, stored), "w", encoding="utf-8") as fh:
            fh.write(content)
        db.execute(
            "INSERT INTO documents (company_id, name, stored_name, mime, size, uploaded_by, uploaded_at, categorie) VALUES (?, ?, ?, 'text/plain; charset=utf-8', ?, 'admin', ?, ?)",
            (cid, fname, stored, len(content.encode("utf-8")), month_day(-3), "juridique — " + cat),
        )
