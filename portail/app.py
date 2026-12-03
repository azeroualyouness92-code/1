import calendar as cal
import json
import os
import re
import secrets
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, quote, urlparse

import chatbot
import charts
import compta
import ocr
import views
from views import esc, fmt_mad
from db import (
    BASE_DIR,
    DB_PATH,
    IMPORT_DIR,
    STATUTS_FACTURES,
    UPLOAD_DIR,
    day_offset,
    get_db,
    hash_password,
    init_db,
    month_label,
    month_str,
    verify_password,
)

HOST = "127.0.0.1"
PORT = 8000
SESSION_DURATION = 8 * 3600
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
STATIC_FILES = {"pico.min.css": "text/css; charset=utf-8"}
ALLOWED_UPLOADS = {".pdf", ".png", ".jpg", ".jpeg", ".txt", ".md", ".csv", ".doc", ".docx", ".xls", ".xlsx", ".zip"}
MAX_UPLOAD = 10 * 1024 * 1024
MIME_BY_EXT = {
    ".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8", ".csv": "text/csv; charset=utf-8",
    ".doc": "application/msword", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel", ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".zip": "application/zip",
}


def parse_multipart(body, content_type):
    m = re.search(r"boundary=([^;]+)", content_type or "")
    if not m:
        return {}, {}
    boundary = m.group(1).strip().strip('"').encode("utf-8")
    fields, files = {}, {}
    for part in body.split(b"--" + boundary):
        part = part.strip(b"\r\n")
        if not part or part == b"--":
            continue
        if part.endswith(b"--"):
            part = part[:-2]
        head, sep, data = part.partition(b"\r\n\r\n")
        if not sep:
            continue
        headers = head.decode("utf-8", "replace")
        name = re.search(r'name="([^"]*)"', headers)
        fname = re.search(r'filename="([^"]*)"', headers)
        ctype = re.search(r"Content-Type:\s*([^\r\n]+)", headers, re.I)
        if not name:
            continue
        if data.endswith(b"\r\n"):
            data = data[:-2]
        if fname and fname.group(1):
            files[name.group(1)] = {
                "filename": fname.group(1),
                "content_type": ctype.group(1).strip() if ctype else "application/octet-stream",
                "data": data,
            }
        else:
            fields.setdefault(name.group(1), []).append(data.decode("utf-8", "replace"))
    return fields, files


def save_upload(fileinfo):
    original = os.path.basename(fileinfo["filename"]) or "fichier"
    ext = os.path.splitext(original)[1].lower()
    if ext not in ALLOWED_UPLOADS:
        return None, None, "Type de fichier non autorisé (%s). Autorisés : PDF, images, txt, csv, Word, Excel, zip." % (ext or "sans extension")
    if not fileinfo["data"]:
        return None, None, "Fichier vide."
    if len(fileinfo["data"]) > MAX_UPLOAD:
        return None, None, "Fichier trop volumineux (max 10 Mo)."
    stored = secrets.token_hex(16) + ext
    with open(os.path.join(UPLOAD_DIR, stored), "wb") as fh:
        fh.write(fileinfo["data"])
    mime = MIME_BY_EXT.get(ext, "application/octet-stream")
    return stored, mime, None


def to_float(value):
    try:
        return round(float(str(value).replace(",", ".").strip()), 2)
    except (ValueError, TypeError):
        return 0.0


def entry_src_link(db, e):
    if e.get("invoice_id"):
        inv = db.execute("SELECT numero, company_id, document_id FROM invoices WHERE id = ?", (e["invoice_id"],)).fetchone()
        if inv:
            h = '<a href="/societe?id=' + str(inv["company_id"]) + '#factures">facture ' + esc(inv["numero"]) + "</a>"
            if inv["document_id"]:
                h += ' <a class="btn btn-small" href="/document?id=' + str(inv["document_id"]) + '">doc</a>'
            return h
        return "facture #" + str(e["invoice_id"])
    if e.get("batch_id"):
        return '<a href="/compta/import/apercu?batch=' + str(e["batch_id"]) + '">lot import #' + str(e["batch_id"]) + "</a>"
    return "saisie manuelle"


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

    def send_json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, path, mime, download_name=None):
        with open(path, "rb") as fh:
            data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        if download_name:
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(download_name))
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
        if not row:
            db.close()
            return None
        user = dict(row)
        emp = db.execute("SELECT company_id FROM employees WHERE user_id = ?", (user["id"],)).fetchone()
        user["company_id"] = emp["company_id"] if emp else None
        db.close()
        return user

    def read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def can_edit_company(self, user, cid):
        if user["role"] == "admin":
            return True
        try:
            return user["role"] == "responsable" and user.get("company_id") == int(cid)
        except (ValueError, TypeError):
            return False

    def in_scope(self, user, cid):
        if user["role"] == "admin":
            return True
        try:
            return user.get("company_id") == int(cid)
        except (ValueError, TypeError):
            return False

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == "/login":
            if self.current_user():
                return self.redirect("/")
            return self.send_html(views.login_html())
        if path == "/logout":
            token = self.get_session_token()
            if token:
                db = get_db()
                db.execute("DELETE FROM sessions WHERE token = ?", (token,))
                db.commit()
                db.close()
            return self.redirect("/login", [("Set-Cookie", "session=; HttpOnly; Path=/; Max-Age=0")])
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if path.startswith("/static/"):
            name = path[len("/static/"):]
            if name in STATIC_FILES:
                return self.send_file(os.path.join(STATIC_DIR, name), STATIC_FILES[name])
            self.send_response(404)
            self.end_headers()
            return
        user = self.current_user()
        if not user:
            return self.redirect("/login")
        if path == "/":
            if user["role"] == "admin":
                return self.render_dashboard(user)
            if user.get("company_id"):
                return self.redirect("/societe?id=%d" % user["company_id"])
            return self.send_html(views.simple_message_page("Accès restreint", "Votre compte n'est rattaché à aucune société. Contactez l'administrateur.", user), status=403)
        if path == "/portail":
            return self.render_hub(user)
        if path == "/societe":
            return self.render_company(user, query)
        if path == "/calendrier":
            return self.render_calendar(user, query)
        if path == "/documents":
            return self.render_documents(user, query)
        if path == "/recherche":
            return self.render_search(user, query)
        if path == "/document":
            return self.download_document(user, query)
        if path == "/chat":
            return self.send_html(views.chat_html(user))
        if path == "/compte/nouveau":
            if user["role"] != "admin":
                return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
            db = get_db()
            companies = db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()
            db.close()
            return self.send_html(views.compte_form_html(user, companies))
        if path == "/societe/editer":
            return self.render_societe_edit(user, query)
        if path == "/societe/logo":
            return self.serve_logo(user, query)
        if path == "/compta" or path.startswith("/compta/"):
            return self.render_compta(user, path, query)
        self.send_html(views.simple_message_page("Introuvable", "Cette page n'existe pas.", user), status=404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        content_type = self.headers.get("Content-Type") or ""
        if path == "/login":
            body = parse_qs(self.read_body().decode("utf-8"))
            return self.handle_login(body)
        user = self.current_user()
        if not user:
            return self.redirect("/login")
        if "multipart/form-data" in content_type:
            body = self.read_body()
            if len(body) > MAX_UPLOAD + 1024 * 1024:
                return self.send_html(views.simple_message_page("Fichier trop gros", "Max 10 Mo.", user), status=413)
            fields, files = parse_multipart(body, content_type)
        else:
            fields, files = parse_qs(self.read_body().decode("utf-8")), {}
        if path == "/chat/message":
            db = get_db()
            reply = chatbot.answer(fields.get("message", [""])[0], db, user)
            db.close()
            return self.send_json({"reply": reply})
        if path == "/compte/nouveau":
            if user["role"] != "admin":
                return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
            return self.create_account(user, fields)
        if path == "/societe/nouvelle":
            if user["role"] != "admin":
                return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
            return self.create_company(user, fields)
        if path == "/kpi/nouvelle":
            if user["role"] != "admin":
                return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
            return self.create_kpi(user, fields)
        if path == "/tache/nouvelle":
            return self.create_task(user, fields)
        if path == "/mission/nouvelle":
            return self.create_mission(user, fields)
        if path == "/mission/statut":
            return self.update_mission_statut(user, fields)
        if path == "/mission/supprimer":
            return self.delete_mission(user, fields)
        if path == "/juridique/upload":
            return self.upload_juridique(user, fields, files)
        if path == "/objectif/nouveau":
            return self.create_objective(user, fields)
        if path == "/client/nouveau":
            return self.create_client(user, fields)
        if path == "/facture/enregistrer":
            return self.save_invoice(user, fields)
        if path == "/facture/import":
            return self.import_invoice(user, fields, files)
        if path == "/documents/upload":
            return self.upload_document(user, fields, files)
        if path == "/document/supprimer":
            return self.delete_document(user, fields)
        if path == "/societe/editer":
            return self.update_societe(user, fields, files)
        if path == "/compta/ecriture":
            return self.post_ecriture(user, fields)
        if path == "/compta/plan":
            return self.add_account(user, fields)
        if path == "/compta/import":
            return self.import_sage(user, fields, files)
        if path == "/compta/import/valider":
            return self.validate_import(user, fields)
        if path == "/compta/regenerer":
            return self.regenerer(user)
        return self.redirect("/")

    def home_target(self, db, row):
        if row["role"] == "admin":
            return "/portail"
        emp = db.execute("SELECT company_id FROM employees WHERE user_id = ?", (row["id"],)).fetchone()
        return "/societe?id=%d" % emp["company_id"] if emp else "/"

    def handle_login(self, body):
        username = body.get("username", [""])[0].strip()
        password = body.get("password", [""])[0]
        db = get_db()
        db.execute("DELETE FROM sessions WHERE created_at < ?", (int(time.time()) - SESSION_DURATION,))
        row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        ok = row is not None and verify_password(password, row["salt"], row["password_hash"])
        if not ok:
            db.close()
            return self.send_html(views.login_html("Identifiants incorrects."), status=401)
        token = secrets.token_hex(32)
        db.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row["id"], int(time.time())))
        target = self.home_target(db, row)
        db.commit()
        db.close()
        self.redirect(target, [("Set-Cookie", "session=" + token + "; HttpOnly; Path=/; SameSite=Lax")])

    def create_account(self, user, body):
        username = body.get("username", [""])[0].strip()
        password = body.get("password", [""])[0]
        nom = body.get("nom", [""])[0].strip()
        poste = body.get("poste", [""])[0].strip()
        email = body.get("email", [""])[0].strip()
        societe = body.get("societe", [""])[0]
        role = body.get("role", ["employe"])[0]
        if role not in ("employe", "responsable", "admin"):
            role = "employe"
        db = get_db()
        companies = db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()

        def fail(message):
            db.close()
            self.send_html(views.compte_form_html(user, companies, message, body), status=400)

        if not username or not password or not nom or not societe:
            return fail("Les champs marqués d'un * sont obligatoires.")
        if db.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            return fail("Ce nom d'utilisateur est déjà pris.")
        if not db.execute("SELECT 1 FROM companies WHERE id = ?", (societe,)).fetchone():
            return fail("Société inconnue.")
        salt, digest = hash_password(password)
        cursor = db.execute("INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, ?)", (username, salt, digest, role))
        db.execute(
            "INSERT INTO employees (company_id, name, role, email, user_id) VALUES (?, ?, ?, ?, ?)",
            (societe, nom, poste, email, cursor.lastrowid),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe)

    def create_company(self, user, body):
        name = body.get("name", [""])[0].strip()
        if not name:
            return self.redirect("/")
        db = get_db()
        is_mother = 1 if not db.execute("SELECT 1 FROM companies LIMIT 1").fetchone() else 0
        db.execute(
            "INSERT INTO companies (name, secteur, ville, ice, is_mother, objectif_ca) VALUES (?, ?, ?, ?, ?, ?)",
            (name, body.get("secteur", [""])[0].strip(), body.get("ville", [""])[0].strip(), body.get("ice", [""])[0].strip(), is_mother, to_float(body.get("objectif_ca", ["0"])[0])),
        )
        db.commit()
        db.close()
        self.redirect("/")

    def create_kpi(self, user, body):
        societe = body.get("societe", [""])[0]
        month = body.get("month", [""])[0].strip()
        if not re.match(r"^\d{4}-\d{2}$", month):
            month = month_str(0)
        db = get_db()
        db.execute(
            "INSERT INTO kpi_monthly (company_id, month, ca, depenses, tasks_total, tasks_done) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(company_id, month) DO UPDATE SET ca=excluded.ca, depenses=excluded.depenses, tasks_total=excluded.tasks_total, tasks_done=excluded.tasks_done",
            (societe, month, to_float(body.get("ca", ["0"])[0]), to_float(body.get("depenses", ["0"])[0]), int(body.get("tasks_total", ["0"])[0] or 0), int(body.get("tasks_done", ["0"])[0] or 0)),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#apercu")

    def create_task(self, user, body):
        societe = body.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez modifier que votre société.", user), status=403)
        db = get_db()
        db.execute(
            "INSERT INTO tasks (company_id, employee_id, objective_id, mission_id, title, description, status, due_date, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                societe,
                body.get("employe", [""])[0] or db.execute("SELECT id FROM employees WHERE company_id = ? LIMIT 1", (societe,)).fetchone()["id"],
                body.get("objectif", [""])[0] or None,
                body.get("mission", [""])[0] or None,
                body.get("title", [""])[0].strip(),
                body.get("description", [""])[0].strip(),
                body.get("statut", ["À faire"])[0],
                body.get("due_date", [""])[0] or None,
                day_offset(0),
            ),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#taches")

    def create_objective(self, user, body):
        societe = body.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez modifier que votre société.", user), status=403)
        db = get_db()
        db.execute(
            "INSERT INTO objectives (company_id, label, target, deadline, created_at) VALUES (?, ?, ?, ?, ?)",
            (societe, body.get("label", [""])[0].strip(), to_float(body.get("target", ["0"])[0]), body.get("deadline", [""])[0] or None, day_offset(0)),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#objectifs")

    def create_client(self, user, body):
        societe = body.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez modifier que votre société.", user), status=403)
        db = get_db()
        db.execute(
            "INSERT INTO clients (company_id, name, contact, email, phone) VALUES (?, ?, ?, ?, ?)",
            (societe, body.get("name", [""])[0].strip(), body.get("contact", [""])[0].strip(), body.get("email", [""])[0].strip(), body.get("phone", [""])[0].strip()),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#clients")

    def save_invoice(self, user, fields):
        societe = fields.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez modifier que votre société.", user), status=403)
        db = get_db()
        doc_id = fields.get("document_id", [""])[0] or None
        db.execute(
            "INSERT INTO invoices (company_id, type, numero, date, echeance, fournisseur, prestation, ht, tva, ttc, statut, document_id, ocr_text, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                societe,
                fields.get("type", ["recue"])[0],
                fields.get("numero", [""])[0].strip(),
                fields.get("date", [""])[0],
                fields.get("echeance", [""])[0],
                fields.get("fournisseur", [""])[0].strip(),
                fields.get("prestation", [""])[0].strip(),
                to_float(fields.get("ht", ["0"])[0]),
                to_float(fields.get("tva", ["0"])[0]),
                to_float(fields.get("ttc", ["0"])[0]),
                fields.get("statut", ["brouillon"])[0],
                doc_id,
                "",
                day_offset(0),
            ),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#factures")

    def import_invoice(self, user, fields, files):
        societe = fields.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez importer que pour votre société.", user), status=403)
        finfo = files.get("file")
        if not finfo:
            return self.redirect("/societe?id=" + societe + "#factures")
        stored, mime, err = save_upload(finfo)
        if err:
            return self.send_html(views.simple_message_page("Import impossible", err, user), status=400)
        path = os.path.join(UPLOAD_DIR, stored)
        raw_text = ocr.extract_text(path)
        parsed = ocr.parse_invoice(raw_text)
        db = get_db()
        cur = db.execute(
            "INSERT INTO documents (company_id, name, stored_name, mime, size, uploaded_by, uploaded_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (societe, os.path.basename(finfo["filename"]), stored, mime, len(finfo["data"]), user["username"], day_offset(0)),
        )
        doc_id = cur.lastrowid
        db.commit()
        db.close()
        doc = {"id": doc_id, "name": os.path.basename(finfo["filename"]), "mime": mime}
        self.send_html(views.ocr_result_html(user, societe, doc, parsed, raw_text))

    def upload_document(self, user, fields, files):
        finfo = files.get("file")
        if not finfo:
            return self.redirect("/documents")
        societe = fields.get("societe", [""])[0] or None
        if societe and not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Espace documentaire réservé à votre société.", user), status=403)
        stored, mime, err = save_upload(finfo)
        if err:
            db = get_db()
            docs, companies = self.documents_data(user, {}, "")
            db.close()
            return self.send_html(views.documents_html(user, docs, companies, "", "", False, err), status=400)
        name = fields.get("name", [""])[0].strip() or os.path.basename(finfo["filename"])
        db = get_db()
        db.execute(
            "INSERT INTO documents (company_id, name, stored_name, mime, size, uploaded_by, uploaded_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (societe, name, stored, mime, len(finfo["data"]), user["username"], day_offset(0)),
        )
        db.commit()
        db.close()
        self.redirect("/documents")

    def create_mission(self, user, body):
        societe = body.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez modifier que votre société.", user), status=403)
        db = get_db()
        db.execute(
            "INSERT INTO missions (company_id, client_id, title, description, date_debut, date_fin, budget, statut, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                societe,
                body.get("client", [""])[0] or None,
                body.get("title", [""])[0].strip(),
                body.get("description", [""])[0].strip(),
                body.get("date_debut", [""])[0] or None,
                body.get("date_fin", [""])[0] or None,
                to_float(body.get("budget", ["0"])[0]),
                body.get("statut", ["préparation"])[0],
                day_offset(0),
            ),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#missions")

    def update_mission_statut(self, user, body):
        societe = body.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez modifier que votre société.", user), status=403)
        mid = body.get("id", [""])[0]
        statut = body.get("statut", [""])[0]
        db = get_db()
        row = db.execute("SELECT company_id FROM missions WHERE id = ?", (mid,)).fetchone()
        if not row or str(row["company_id"]) != str(societe):
            db.close()
            return self.send_html(views.simple_message_page("Interdit", "Mission introuvable.", user), status=403)
        db.execute("UPDATE missions SET statut = ? WHERE id = ?", (statut, mid))
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#missions")

    def delete_mission(self, user, body):
        societe = body.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez modifier que votre société.", user), status=403)
        mid = body.get("id", [""])[0]
        db = get_db()
        row = db.execute("SELECT company_id FROM missions WHERE id = ?", (mid,)).fetchone()
        if not row or str(row["company_id"]) != str(societe):
            db.close()
            return self.send_html(views.simple_message_page("Interdit", "Mission introuvable.", user), status=403)
        db.execute("UPDATE tasks SET mission_id = NULL WHERE mission_id = ?", (mid,))
        db.execute("DELETE FROM missions WHERE id = ?", (mid,))
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#missions")

    def upload_juridique(self, user, fields, files):
        finfo = files.get("file")
        societe = fields.get("societe", [""])[0]
        if not finfo:
            return self.redirect("/societe?id=" + societe + "#juridique")
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Dossier juridique réservé à votre société.", user), status=403)
        stored, mime, err = save_upload(finfo)
        if err:
            return self.send_html(views.simple_message_page("Upload impossible", err, user), status=400)
        name = fields.get("name", [""])[0].strip() or os.path.basename(finfo["filename"])
        categorie = "juridique — " + (fields.get("categorie", ["Autre"])[0] or "Autre")
        db = get_db()
        db.execute(
            "INSERT INTO documents (company_id, name, stored_name, mime, size, uploaded_by, uploaded_at, categorie) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (societe, name, stored, mime, len(finfo["data"]), user["username"], day_offset(0), categorie),
        )
        db.commit()
        db.close()
        self.redirect("/societe?id=" + societe + "#juridique")

    def delete_document(self, user, fields):
        did = fields.get("id", [""])[0]
        retour = fields.get("retour", ["/documents"])[0]
        if not retour.startswith("/"):
            retour = "/documents"
        db = get_db()
        row = db.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
        if not row:
            db.close()
            return self.redirect(retour)
        if user["role"] != "admin" and not self.can_edit_company(user, str(row["company_id"] or "")):
            db.close()
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez supprimer que les documents de votre société.", user), status=403)
        try:
            os.remove(os.path.join(UPLOAD_DIR, row["stored_name"]))
        except OSError:
            pass
        db.execute("DELETE FROM documents WHERE id = ?", (did,))
        db.execute("UPDATE invoices SET document_id = NULL WHERE document_id = ?", (did,))
        db.commit()
        db.close()
        self.redirect(retour)

    def download_document(self, user, query):
        did = query.get("id", [""])[0]
        db = get_db()
        doc = db.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
        db.close()
        if not doc:
            return self.send_html(views.simple_message_page("Introuvable", "Document introuvable.", user), status=404)
        if doc["company_id"] and not self.in_scope(user, doc["company_id"]):
            return self.send_html(views.simple_message_page("Interdit", "Ce document appartient à une autre société.", user), status=403)
        path = os.path.join(UPLOAD_DIR, doc["stored_name"])
        if os.path.basename(path) != doc["stored_name"] or not os.path.isfile(path):
            return self.send_html(views.simple_message_page("Introuvable", "Fichier absent sur le serveur.", user), status=404)
        self.send_file(path, doc["mime"], doc["name"])

    def documents_data(self, user, query, _unused):
        q = query.get("q", [""])[0].strip()
        societe = query.get("societe", [""])[0]
        db = get_db()
        sql = "SELECT d.*, c.name AS company_name FROM documents d LEFT JOIN companies c ON c.id = d.company_id WHERE 1=1"
        params = []
        if q:
            sql += " AND d.name LIKE ?"
            params.append("%" + q + "%")
        if societe:
            sql += " AND (d.company_id = ? OR d.company_id IS NULL)"
            params.append(societe)
        elif user["role"] != "admin" and user.get("company_id"):
            sql += " AND (d.company_id = ? OR d.company_id IS NULL)"
            params.append(user["company_id"])
        sql += " ORDER BY d.uploaded_at DESC, d.id DESC"
        docs = db.execute(sql, params).fetchall()
        companies = db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()
        return docs, companies

    def render_documents(self, user, query):
        db = get_db()
        docs, companies = self.documents_data(user, query, "")
        db.close()
        q = query.get("q", [""])[0]
        societe = query.get("societe", [""])[0]
        can_upload = user["role"] == "admin" or user["role"] == "responsable"
        self.send_html(views.documents_html(user, docs, companies, q, societe, can_upload))

    def render_search(self, user, query):
        q = query.get("q", [""])[0].strip()
        if len(q) < 2:
            return self.redirect("/")
        db = get_db()
        is_admin = user["role"] == "admin"
        cid = user.get("company_id")
        ql = q.lower()

        def score(*texts):
            best = 3
            for t in texts:
                t = (t or "").lower()
                if not t:
                    continue
                if t == ql:
                    return 0
                if t.startswith(ql):
                    best = min(best, 1)
                elif ql in t:
                    best = min(best, 2)
            return best

        def hl(text):
            t = esc(text or "")
            if not q:
                return t
            return re.sub(re.escape(esc(q)), lambda m: "<mark>" + m.group(0) + "</mark>", t, flags=re.IGNORECASE)

        def in_scope_company(row_cid):
            return is_admin or (cid and row_cid == cid)

        def add_group(title, items, limit=8):
            items = sorted(items, key=lambda r: r[0])[:limit]
            groups.append((title, [(href, hl(t), sub) for _s, href, t, sub in items]))

        groups = []
        items = []
        for c in db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall():
            if not in_scope_company(c["id"]):
                continue
            s = score(c["name"], c["secteur"], c["ville"], c["ice"], c["rc"], c["nif"], c["adresse"])
            if s < 3:
                items.append((s, "/societe?id=%d" % c["id"], c["name"], "%s · %s · ICE %s" % (c["secteur"] or "—", c["ville"] or "—", c["ice"] or "—")))
        add_group("Sociétés", items)
        items = []
        for m in db.execute("SELECT m.*, c.name AS company_name, cl.name AS client_name FROM missions m JOIN companies c ON c.id = m.company_id LEFT JOIN clients cl ON cl.id = m.client_id").fetchall():
            if not in_scope_company(m["company_id"]):
                continue
            s = score(m["title"], m["description"], m["client_name"])
            if s < 3:
                items.append((s, "/societe?id=%d#missions" % m["company_id"], m["title"], "%s · %s → %s · %s" % (m["company_name"], m["date_debut"] or "?", m["date_fin"] or "?", m["statut"])))
        add_group("Missions", items)
        items = []
        for t in db.execute("SELECT t.*, c.name AS company_name, e.name AS employee_name, mi.title AS mission_label FROM tasks t JOIN companies c ON c.id = t.company_id JOIN employees e ON e.id = t.employee_id LEFT JOIN missions mi ON mi.id = t.mission_id").fetchall():
            if not in_scope_company(t["company_id"]):
                continue
            s = score(t["title"], t["description"], t["employee_name"], t["mission_label"])
            if s < 3:
                items.append((s, "/societe?id=%d#taches" % t["company_id"], t["title"], "%s · %s · échéance %s · %s" % (t["company_name"], t["employee_name"], t["due_date"] or "—", t["status"])))
        add_group("Tâches", items)
        items = []
        for i in db.execute("SELECT i.*, c.name AS company_name FROM invoices i JOIN companies c ON c.id = i.company_id").fetchall():
            if not in_scope_company(i["company_id"]):
                continue
            s = score(i["numero"], i["fournisseur"], i["prestation"])
            if s < 3:
                href = "/document?id=%d" % i["document_id"] if i["document_id"] else "/societe?id=%d#factures" % i["company_id"]
                items.append((s, href, i["numero"] + " — " + (i["fournisseur"] or ""), "%s · %s · %s · %s" % (i["company_name"], i["type"], i["statut"], fmt_mad(i["ttc"]))))
        add_group("Factures", items)
        items = []
        for d in db.execute("SELECT d.*, c.name AS company_name FROM documents d LEFT JOIN companies c ON c.id = d.company_id").fetchall():
            if not (is_admin or d["company_id"] is None or (cid and d["company_id"] == cid)):
                continue
            s = score(d["name"], d["categorie"], d["company_name"])
            if s < 3:
                items.append((s, "/document?id=%d" % d["id"], d["name"], "%s · %s · par %s" % (d["categorie"] or "document", d["company_name"] or "groupe", d["uploaded_by"])))
        add_group("Documents", items)
        items = []
        for e in db.execute("SELECT e.*, c.name AS company_name FROM employees e JOIN companies c ON c.id = e.company_id").fetchall():
            if not in_scope_company(e["company_id"]):
                continue
            s = score(e["name"], e["email"], e["role"])
            if s < 3:
                items.append((s, "/societe?id=%d#employes" % e["company_id"], e["name"], "%s · %s · %s" % (e["company_name"], e["role"], e["email"])))
        add_group("Employés", items)
        items = []
        for cl in db.execute("SELECT cl.*, c.name AS company_name FROM clients cl JOIN companies c ON c.id = cl.company_id").fetchall():
            if not in_scope_company(cl["company_id"]):
                continue
            s = score(cl["name"], cl["contact"], cl["email"], cl["phone"])
            if s < 3:
                items.append((s, "/societe?id=%d#clients" % cl["company_id"], cl["name"], "%s · contact %s · %s" % (cl["company_name"], cl["contact"] or "—", cl["email"] or "—")))
        add_group("Clients", items)
        items = []
        for e in db.execute("SELECT e.*, c.name AS company_name FROM entries e JOIN companies c ON c.id = e.company_id").fetchall():
            if not in_scope_company(e["company_id"]):
                continue
            s = score(e["piece"], e["label"], e["journal"])
            if s < 3:
                items.append((s, "/compta/journal?societe=%d" % e["company_id"], e["piece"] + " — " + e["label"], "%s · journal %s · %s" % (e["company_name"], e["journal"], e["date"])))
        add_group("Écritures (compta)", items)
        db.close()
        self.send_html(views.search_html(user, q, groups))

    def dashboard_ctx(self, companies):
        db = get_db()
        month = month_str(0)
        rows = []
        for c in companies:
            ca = compta.ca_mois(db, c["id"], month)
            dep = compta.depenses_mois(db, c["id"], month)
            tt = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE company_id = ?", (c["id"],)).fetchone()["n"]
            td = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE company_id = ? AND status = 'Terminé'", (c["id"],)).fetchone()["n"]
            obj = db.execute("SELECT * FROM objectives WHERE company_id = ? ORDER BY id DESC LIMIT 1", (c["id"],)).fetchone()
            if obj:
                ot = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ?", (obj["id"],)).fetchone()["n"]
                od = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ? AND status = 'Terminé'", (obj["id"],)).fetchone()["n"]
                pct = 100 * od / ot if ot else (100 * ca / c["objectif_ca"] if c["objectif_ca"] else 0)
            else:
                pct = 100 * ca / c["objectif_ca"] if c["objectif_ca"] else 0
            row = dict(c)
            row.update(ca=ca, dep=dep, benef=ca - dep, marge=(100 * (ca - dep) / ca) if ca else 0, obj_pct=pct, tt=tt, td=td)
            rows.append(row)
        filiales = [r for r in rows if not r["is_mother"]]
        ca_t = sum(r["ca"] for r in filiales)
        dep_t = sum(r["dep"] for r in filiales)
        totals = {
            "ca": ca_t,
            "dep": dep_t,
            "benefice": ca_t - dep_t,
            "marge": (100 * (ca_t - dep_t) / ca_t) if ca_t else 0,
            "tasks_done": sum(r["td"] for r in rows),
            "tasks_total": sum(r["tt"] for r in rows),
            "creances": db.execute("SELECT COALESCE(SUM(ttc),0) AS s FROM invoices WHERE type='emise' AND statut='impayée'").fetchone()["s"],
        }
        alerts = []
        imp = db.execute("SELECT i.*, c.name AS cn FROM invoices i JOIN companies c ON c.id=i.company_id WHERE i.type='emise' AND i.statut='impayée' ORDER BY i.echeance LIMIT 5").fetchall()
        for i in imp:
            alerts.append({"text": "Facture émise impayée : %s — %s — %.2f MAD (échéance %s)" % (i["numero"], i["cn"], i["ttc"], i["echeance"] or "?"), "href": "/compta/balance-agee?societe=%d" % i["company_id"]})
        a_venir = db.execute("SELECT COUNT(*) AS n FROM invoices WHERE statut='à venir'").fetchone()["n"]
        if a_venir:
            alerts.append({"text": "%d facture(s) à venir ce mois-ci." % a_venir, "href": "/compta/balance-agee"})
        late = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE status != 'Terminé' AND due_date < ?", (day_offset(0),)).fetchone()["n"]
        if late:
            alerts.append({"text": "%d tâche(s) en retard." % late, "href": "/calendrier"})
        chart_benef = charts.bar_chart([(r["name"], r["benef"]) for r in filiales], color="#14171c")
        all_tasks = db.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status").fetchall()
        donut = charts.donut_chart([(s["status"], s["n"], c) for s, c in zip(all_tasks, ["#b97a0a", "#1d4ed8", "#177a4c"])])
        months = db.execute("SELECT DISTINCT substr(date,1,7) AS m FROM invoices ORDER BY m DESC LIMIT 3").fetchall()
        months = sorted(m["m"] for m in months if re.match(r"^\d{4}-\d{2}$", m["m"])) or [month]
        series = []
        for m in months:
            v = db.execute("SELECT COALESCE(SUM(i.ht),0) AS s FROM invoices i JOIN companies c ON c.id=i.company_id WHERE i.type='emise' AND c.is_mother=0 AND i.date LIKE ?", (m + "-%",)).fetchone()["s"]
            series.append(v)
        chart_line = charts.line_chart([("CA groupe (HT)", series, "#14171c")], [month_label(m) for m in months])
        db.close()
        return totals, rows, chart_benef, donut, chart_line, alerts

    def render_hub(self, user):
        if user["role"] != "admin":
            cid = user.get("company_id")
            return self.redirect("/societe?id=%d" % cid if cid else "/login")
        db = get_db()
        month = month_str(0)
        rows = []
        for c in db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall():
            ca = compta.ca_mois(db, c["id"], month)
            open_t = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE company_id = ? AND status != 'Terminé'", (c["id"],)).fetchone()["n"]
            late = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE company_id = ? AND status != 'Terminé' AND due_date < ?", (c["id"], day_offset(0))).fetchone()["n"]
            imp = db.execute("SELECT COUNT(*) AS n FROM invoices WHERE company_id = ? AND type = 'emise' AND statut IN ('impayée', 'à venir')", (c["id"],)).fetchone()["n"]
            missions = db.execute("SELECT COUNT(*) AS n FROM missions WHERE company_id = ? AND statut != 'terminée'", (c["id"],)).fetchone()["n"]
            docs = db.execute("SELECT COUNT(*) AS n FROM documents WHERE company_id = ?", (c["id"],)).fetchone()["n"]
            rows.append(dict(c, ca=ca, open_t=open_t, late=late, imp_n=imp, missions=missions, docs=docs))
        db.close()
        if not rows:
            return self.send_html(views.start_html(user))
        self.send_html(views.hub_html(user, rows))

    def render_dashboard(self, user):
        db = get_db()
        companies = db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()
        if not companies:
            db.close()
            return self.send_html(views.start_html(user))
        recos = chatbot.recommendations(db, None)
        db.close()
        totals, rows, chart_benef, donut, chart_line, alerts = self.dashboard_ctx(companies)
        self.send_html(views.dashboard_html(user, totals, rows, chart_benef, donut, chart_line, alerts, views.societe_form_html(), views.kpi_form_html(companies), recos=recos))

    def render_company(self, user, query):
        cid = query.get("id", [""])[0]
        if not cid or not self.in_scope(user, cid):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez voir que votre société.", user), status=403)
        db = get_db()
        c = db.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
        if not c:
            db.close()
            return self.send_html(views.simple_message_page("Introuvable", "Société introuvable.", user), status=404)
        kpis = db.execute("SELECT * FROM kpi_monthly WHERE company_id = ? ORDER BY month DESC LIMIT 3", (cid,)).fetchall()
        kpis = sorted(kpis, key=lambda r: r["month"])
        chart_line = charts.line_chart([("CA", [k["ca"] for k in kpis], "#14171c"), ("Dépenses", [k["depenses"] for k in kpis], "#b97a0a")], [month_label(k["month"]) for k in kpis])
        employees = db.execute("SELECT e.*, u.username FROM employees e LEFT JOIN users u ON u.id = e.user_id WHERE e.company_id = ? ORDER BY e.name", (cid,)).fetchall()
        clients = db.execute("SELECT * FROM clients WHERE company_id = ? ORDER BY name", (cid,)).fetchall()
        tasks = db.execute(
            "SELECT t.*, e.name AS employee_name, o.label AS obj_label, m.title AS mission_label FROM tasks t JOIN employees e ON e.id = t.employee_id LEFT JOIN objectives o ON o.id = t.objective_id LEFT JOIN missions m ON m.id = t.mission_id WHERE t.company_id = ? ORDER BY t.due_date, t.id",
            (cid,),
        ).fetchall()
        objectives = []
        for o in db.execute("SELECT * FROM objectives WHERE company_id = ? ORDER BY id", (cid,)).fetchall():
            ot = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ?", (o["id"],)).fetchone()["n"]
            od = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ? AND status = 'Terminé'", (o["id"],)).fetchone()["n"]
            objectives.append(dict(o, total=ot, done=od, pct=int(100 * od / ot) if ot else 0))
        invoices = db.execute("SELECT * FROM invoices WHERE company_id = ? ORDER BY date DESC, id DESC", (cid,)).fetchall()
        docs = db.execute("SELECT * FROM documents WHERE company_id = ? OR company_id IS NULL ORDER BY uploaded_at DESC", (cid,)).fetchall()
        missions = []
        for m in db.execute("SELECT m.*, cl.name AS client_name FROM missions m LEFT JOIN clients cl ON cl.id = m.client_id WHERE m.company_id = ? ORDER BY m.date_debut, m.id", (cid,)).fetchall():
            mt = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE mission_id = ?", (m["id"],)).fetchone()["n"]
            md = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE mission_id = ? AND status = 'Terminé'", (m["id"],)).fetchone()["n"]
            missions.append(dict(m, total=mt, done=md, pct=int(100 * md / mt) if mt else 0))
        juridique = db.execute("SELECT * FROM documents WHERE company_id = ? AND categorie LIKE 'juridique%' ORDER BY uploaded_at DESC, id DESC", (cid,)).fetchall()
        plan_mois = query.get("mois", [""])[0]
        if not re.match(r"^\d{4}-\d{2}$", plan_mois):
            plan_mois = month_str(0)
        y, mo = int(plan_mois[:4]), int(plan_mois[5:7])
        ny, nm = (y - 1, 12) if mo == 1 else (y, mo - 1)
        plan_prev = "%04d-%02d" % (ny, nm)
        ny, nm = (y + 1, 1) if mo == 12 else (y, mo + 1)
        plan_next = "%04d-%02d" % (ny, nm)
        gantt_rows = []
        for m in missions:
            mtasks = db.execute("SELECT title, status, due_date FROM tasks WHERE mission_id = ? AND due_date LIKE ? ORDER BY due_date", (m["id"], plan_mois + "-%")).fetchall()
            gantt_rows.append(dict(m, tasks=[dict(t) for t in mtasks]))
        gantt = charts.gantt_chart(gantt_rows, plan_mois, day_offset(0))
        db.close()
        can_edit = self.can_edit_company(user, cid)
        self.send_html(views.company_html(user, c, kpis, chart_line, employees, clients, tasks, objectives, invoices, docs, can_edit, missions, juridique, gantt, plan_mois, plan_prev, plan_next))

    def render_calendar(self, user, query):
        m = query.get("mois", [""])[0]
        if not re.match(r"^\d{4}-\d{2}$", m):
            m = month_str(0)
        year, month = int(m[:4]), int(m[5:7])
        today = day_offset(0)
        first_wd, ndays = cal.monthrange(year, month)
        db = get_db()
        sql = "SELECT t.*, c.name AS company_name, e.name AS employee_name FROM tasks t JOIN companies c ON c.id = t.company_id JOIN employees e ON e.id = t.employee_id WHERE t.due_date LIKE ?"
        params = [m + "-%"]
        if user["role"] != "admin" and user.get("company_id"):
            sql += " AND t.company_id = ?"
            params.append(user["company_id"])
        tasks = db.execute(sql, params).fetchall()
        db.close()
        by_day = {}
        for t in tasks:
            by_day.setdefault(t["due_date"], []).append(t)
        cells = [None] * first_wd
        for d in range(1, ndays + 1):
            dstr = "%04d-%02d-%02d" % (year, month, d)
            cells.append({"date": dstr, "num": d, "tasks": by_day.get(dstr, [])})
        prev_m = month_str(-1) if m != month_str(-1) else m
        y2, m2 = year, month - 1
        if m2 == 0:
            m2, y2 = 12, year - 1
        prev_m = "%04d-%02d" % (y2, m2)
        y3, m3 = year, month + 1
        if m3 == 13:
            m3, y3 = 1, year + 1
        next_m = "%04d-%02d" % (y3, m3)
        db = get_db()
        recos = chatbot.recommendations(db, None if user["role"] == "admin" else user.get("company_id"))
        db.close()
        self.send_html(views.calendar_html(user, year, month, {"today": today, "cells": cells}, recos, prev_m, next_m))


    def compta_scope(self, user):
        if user["role"] == "admin":
            return None
        return user.get("company_id")

    def render_societe_edit(self, user, query):
        if user["role"] != "admin":
            return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
        cid = query.get("id", [""])[0]
        db = get_db()
        c = db.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
        db.close()
        if not c:
            return self.send_html(views.simple_message_page("Introuvable", "Société introuvable.", user), status=404)
        self.send_html(views.societe_edit_html(user, c))

    def serve_logo(self, user, query):
        cid = query.get("id", [""])[0]
        db = get_db()
        c = db.execute("SELECT logo FROM companies WHERE id = ?", (cid,)).fetchone()
        db.close()
        if not c or not c["logo"] or not self.in_scope(user, cid):
            self.send_response(404)
            self.end_headers()
            return
        path = os.path.join(UPLOAD_DIR, c["logo"])
        ext = os.path.splitext(path)[1].lower()
        if os.path.basename(path) != c["logo"] or not os.path.isfile(path):
            self.send_response(404)
            self.end_headers()
            return
        self.send_file(path, MIME_BY_EXT.get(ext, "image/png"))

    def update_societe(self, user, fields, files):
        if user["role"] != "admin":
            return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
        cid = fields.get("id", [""])[0]
        db = get_db()
        sets = []
        params = []
        for key, _label, _typ in views.FICHE_FIELDS:
            if key in fields:
                sets.append(key + " = ?")
                params.append(fields[key][0])
        if sets:
            db.execute("UPDATE companies SET " + ", ".join(sets) + " WHERE id = ?", params + [cid])
        logo = files.get("logo")
        if logo and logo.get("filename") and logo.get("data"):
            ext = os.path.splitext(logo["filename"])[1].lower()
            if ext in (".png", ".jpg", ".jpeg"):
                stored = secrets.token_hex(16) + ext
                with open(os.path.join(UPLOAD_DIR, stored), "wb") as fh:
                    fh.write(logo["data"])
                db.execute("UPDATE companies SET logo = ? WHERE id = ?", (stored, cid))
        db.commit()
        db.close()
        self.redirect("/societe?id=" + cid)

    def render_compta(self, user, path, query):
        scope = self.compta_scope(user)
        societe = query.get("societe", [""])[0]
        mois = query.get("mois", [""])[0] or month_str(0)
        consolidate = user["role"] == "admin" and (societe == "groupe" or societe == "")
        if scope:
            societe = str(scope)
            consolidate = False
        cid = None if consolidate else (int(societe) if societe and societe.isdigit() else None)
        admin = user["role"] == "admin"
        db = get_db()
        companies = db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()
        title = "Vue d'ensemble"

        def last_entries(limit=10):
            if consolidate:
                es = db.execute(
                    "SELECT e.* FROM entries e WHERE e.company_id IN (SELECT id FROM companies WHERE is_mother = 0) AND e.invoice_id NOT IN (SELECT id FROM invoices WHERE fournisseur LIKE 'AZER ADVISERS%') ORDER BY e.date DESC, e.id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            else:
                sql = "SELECT e.* FROM entries e WHERE 1=1"
                params = []
                if cid:
                    sql += " AND e.company_id = ?"
                    params.append(cid)
                sql += " AND e.date LIKE ? ORDER BY e.date DESC, e.id DESC LIMIT ?"
                params.extend([mois + "-%", limit])
                es = db.execute(sql, params).fetchall()
            out = []
            for e in es:
                lines = db.execute("SELECT * FROM entry_lines WHERE entry_id = ?", (e["id"],)).fetchall()
                d = dict(e, lines=[dict(l) for l in lines])
                d["src_link"] = entry_src_link(db, d)
                out.append(d)
            return out

        if path == "/compta":
            if consolidate:
                ca = sum(compta.ca_mois(db, c["id"], mois) for c in companies if not c["is_mother"])
                dep = sum(compta.depenses_mois(db, c["id"], mois) for c in companies if not c["is_mother"])
                t = compta.tva(db, None, mois, consolidate=True)
                resultat = compta.cpc(db, None, mois, consolidate=True)["resultat"]
                banque = sum(compta.tresorerie(db, c["id"]) for c in companies)
            else:
                ca = compta.ca_mois(db, cid, mois) if cid else sum(compta.ca_mois(db, c["id"], mois) for c in companies)
                dep = compta.depenses_mois(db, cid, mois) if cid else sum(compta.depenses_mois(db, c["id"], mois) for c in companies)
                t = compta.tva(db, cid, mois, consolidate=False)
                resultat = compta.cpc(db, cid, mois)["resultat"]
                banque = compta.tresorerie(db, cid) if cid else sum(compta.tresorerie(db, c["id"]) for c in companies)
            months = db.execute("SELECT DISTINCT substr(date,1,7) AS m FROM invoices ORDER BY m DESC LIMIT 3").fetchall()
            months = sorted(m["m"] for m in months if re.match(r"^\d{4}-\d{2}$", m["m"])) or [mois]

            def series_of(fn):
                out = []
                for m in months:
                    if consolidate:
                        v = sum(fn(db, c["id"], m) for c in companies if not c["is_mother"])
                    else:
                        v = fn(db, cid, m) if cid else sum(fn(db, c["id"], m) for c in companies)
                    out.append(v)
                return out

            chart_ca = charts.line_chart([("CA HT", series_of(compta.ca_mois), "#14171c")], [month_label(m) for m in months])
            res_series = []
            for m in months:
                res_series.append(compta.cpc(db, cid if not consolidate else None, m, consolidate=consolidate)["resultat"])
            chart_res = charts.line_chart([("Résultat", res_series, "#177a4c")], [month_label(m) for m in months])
            data = {
                "ca": ca, "depenses": dep, "resultat": resultat, "tva_due": t["due"], "banque": banque,
                "chart_ca": chart_ca, "chart_res": chart_res, "last_entries": views.entries_table_html(last_entries(10), limit=10),
                "societe": societe if not consolidate else "groupe", "mois": mois,
            }
            body = views.compta_overview_body(data)
            if admin:
                body += '<details class="form"><summary>⚙️ Régénérer la comptabilité depuis les factures</summary><form method="post" action="/compta/regenerer"><button class="btn btn-primary" type="submit">Régénérer</button><p class="muted">Recrée toutes les écritures auto à partir des factures (VTE/ACH/BNQ).</p></form></details>'
        elif path in ("/compta/detail-ca", "/compta/detail-depenses"):
            is_ca = path.endswith("detail-ca")
            type_ = "emise" if is_ca else "recue"
            title = "Détail du CA — factures émises (HT)" if is_ca else "Détail des dépenses — factures reçues (HT)"
            rows, total = compta.invoices_detail(db, cid, mois, type_, consolidate)
            body = (
                '<article class="panel"><div class="panel-head"><h2>' + title + " — " + esc(mois) + '</h2>'
                + '<span class="muted">Total HT : <strong>' + fmt_mad(total) + " MAD</strong></span></div>"
                + views.detail_table_html(rows, total) + "</article>"
                + '<p class="muted">Chaque facture est sa propre source : cliquez sur le n° (ou « source ») pour ouvrir le document original. Ces factures génèrent automatiquement les écritures VTE/ACH du journal.</p>'
            )
        elif path == "/compta/journal":
            title = "Journal"
            entries = compta.journal(db, cid, mois)
            for e in entries:
                e["src_link"] = entry_src_link(db, e)
            body = '<article class="panel"><p class="muted">Chaque écriture indique sa source : facture (avec document), lot d\'import Sage, ou saisie manuelle.</p>' + views.entries_table_html(entries) + "</article>"
        elif path == "/compta/grand-livre":
            title = "Grand livre"
            compte = query.get("compte", [""])[0]
            accounts = db.execute("SELECT * FROM accounts ORDER BY code").fetchall()
            sel = "".join('<option value="' + esc(a["code"]) + '"' + (" selected" if a["code"] == compte else "") + ">" + esc(a["code"]) + " — " + esc(a["name"]) + "</option>" for a in accounts)
            rows = ""
            if compte:
                lines = compta.grand_livre(db, compte, cid, mois)
                rows = "".join("<tr><td>" + esc(l["date"]) + "</td><td>" + esc(l["journal"]) + "</td><td>" + esc(l["piece"]) + "</td><td>" + esc(l["label"]) + "</td><td>" + esc(l["line_label"]) + "</td><td>" + (fmt_mad(l["debit"]) if l["debit"] else "") + "</td><td>" + (fmt_mad(l["credit"]) if l["credit"] else "") + "</td></tr>" for l in lines)
            body = ('<form method="get" class="filters"><input type="hidden" name="societe" value="' + esc(societe) + '"><input type="hidden" name="mois" value="' + esc(mois) + '"><select name="compte">' + sel + '</select><button class="btn btn-primary btn-small" type="submit">Voir le compte</button></form>'
                    '<article class="panel">' + ("<table><thead><tr><th>Date</th><th>Journal</th><th>Pièce</th><th>Libellé</th><th>Ligne</th><th>Débit</th><th>Crédit</th></tr></thead><tbody>" + (rows or '<tr><td colspan="7" class="muted">Choisissez un compte.</td></tr>') + "</tbody></table>") + "</article>")
        elif path == "/compta/balance":
            title = "Balance générale"
            body = '<article class="panel"><p class="muted">Cliquez sur un compte pour voir son grand livre.</p>' + views.balance_table_html(compta.balance(db, cid, mois, consolidate), societe if not consolidate else "groupe", mois) + "</article>"
        elif path == "/compta/tva":
            title = "Déclaration TVA"
            body = views.tva_html_body(compta.tva(db, cid, mois, consolidate), societe if not consolidate else "groupe", mois)
        elif path == "/compta/cpc":
            title = "Compte de résultat (CPC simplifié)"
            s = societe if not consolidate else "groupe"
            body = views.cpc_html_body(compta.cpc(db, cid, mois, consolidate)) + (
                '<p style="display:flex;gap:8px;flex-wrap:wrap">'
                '<a class="btn btn-small" href="/compta/detail-ca?societe=' + s + "&mois=" + mois + '">Détail des produits (factures émises)</a>'
                '<a class="btn btn-small" href="/compta/detail-depenses?societe=' + s + "&mois=" + mois + '">Détail des charges (factures reçues)</a>'
                '<a class="btn btn-small" href="/compta/journal?societe=' + s + "&mois=" + mois + '">Journal du mois</a>'
                '<a class="btn btn-small" href="/compta/balance?societe=' + s + "&mois=" + mois + '">Balance</a></p>'
            )
        elif path == "/compta/balance-agee":
            title = "Balance âgée (clients / fournisseurs)"
            body = views.agee_html_body(compta.balance_agee(db, cid))
        elif path == "/compta/plan":
            title = "Plan comptable"
            accounts = db.execute("SELECT * FROM accounts ORDER BY code").fetchall()
            body = views.plan_html_body(accounts)
        elif path == "/compta/ecriture":
            title = "Saisie d'écriture (OD)"
            accounts = db.execute("SELECT * FROM accounts ORDER BY code").fetchall()
            body = views.ecriture_form_html(user, companies, societe, accounts)
        elif path == "/compta/import":
            title = "Importer un fichier Sage"
            try:
                files = sorted(os.listdir(IMPORT_DIR))
            except OSError:
                files = []
            batches = db.execute("SELECT * FROM import_batches ORDER BY id DESC").fetchall()
            body = views.import_list_html(user, files, batches, companies)
        elif path == "/compta/import/apercu":
            title = "Aperçu de l'import"
            bid = query.get("batch", [""])[0]
            batch = db.execute("SELECT * FROM import_batches WHERE id = ?", (bid,)).fetchone()
            if not batch or (scope and batch["company_id"] != scope):
                db.close()
                return self.send_html(views.simple_message_page("Introuvable", "Lot introuvable.", user), status=404)
            lines = db.execute("SELECT * FROM import_lines WHERE batch_id = ? ORDER BY line_no", (bid,)).fetchall()
            entries, errors = compta.group_pieces(compta.import_lines_to_records(lines))
            batch = dict(batch)
            body = views.import_preview_html(user, batch, entries, errors)
        else:
            db.close()
            return self.send_html(views.simple_message_page("Introuvable", "Cette page n'existe pas.", user), status=404)
        db.close()
        tabs = {"/compta": "Vue d'ensemble", "/compta/detail-ca": "Détail CA", "/compta/detail-depenses": "Dépenses", "/compta/journal": "Journal", "/compta/grand-livre": "Grand livre", "/compta/balance": "Balance", "/compta/tva": "TVA", "/compta/cpc": "CPC", "/compta/balance-agee": "Balance âgée", "/compta/plan": "Plan comptable", "/compta/ecriture": "Écriture OD", "/compta/import": "Importer Sage", "/compta/import/apercu": "Importer Sage"}
        self.send_html(views.compta_page(user, title, tabs.get(path, title), societe if not consolidate else "groupe", mois, path, companies, body, admin))

    def post_ecriture(self, user, fields):
        societe = fields.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Vous ne pouvez saisir que pour votre société.", user), status=403)
        comptes = fields.get("compte", [])
        debits = fields.get("debit", [])
        credits = fields.get("credit", [])
        libelles = fields.get("libelle_ligne", [])
        lines = []
        for i, code in enumerate(comptes):
            d = to_float(debits[i]) if i < len(debits) else 0
            c = to_float(credits[i]) if i < len(credits) else 0
            lbl = libelles[i] if i < len(libelles) else ""
            if d or c:
                lines.append((code, d, c, lbl))
        try:
            db = get_db()
            compta.post_entry(
                db,
                societe,
                fields.get("date", [""])[0],
                fields.get("journal", ["OD"])[0] or "OD",
                fields.get("piece", [""])[0],
                fields.get("label", [""])[0],
                lines,
                source="manuel",
            )
            db.commit()
            db.close()
        except ValueError as e:
            db.close()
            db2 = get_db()
            companies = db2.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()
            accounts = db2.execute("SELECT * FROM accounts ORDER BY code").fetchall()
            db2.close()
            return self.send_html(views.compta_page(user, "Saisie d'écriture (OD)", "Écriture OD", societe, month_str(0), "/compta/ecriture", companies, views.ecriture_form_html(user, companies, societe, accounts, str(e)), user["role"] == "admin"), status=400)
        self.redirect("/compta/journal?societe=" + societe)

    def add_account(self, user, fields):
        if user["role"] != "admin":
            return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
        db = get_db()
        db.execute(
            "INSERT OR REPLACE INTO accounts (code, name, classe, type) VALUES (?, ?, ?, ?)",
            (fields.get("code", [""])[0].strip(), fields.get("name", [""])[0].strip(), fields.get("classe", [""])[0].strip(), fields.get("type", ["autre"])[0]),
        )
        db.commit()
        db.close()
        self.redirect("/compta/plan")

    def import_sage(self, user, fields, files):
        societe = fields.get("societe", [""])[0]
        if not self.can_edit_company(user, societe):
            return self.send_html(views.simple_message_page("Interdit", "Import réservé à votre société.", user), status=403)
        existing = fields.get("existing", [""])[0]
        if existing:
            fname = os.path.basename(existing)
            path = os.path.join(IMPORT_DIR, fname)
            if not os.path.isfile(path):
                return self.redirect("/compta/import")
            with open(path, "rb") as fh:
                raw = fh.read()
        else:
            finfo = files.get("file")
            if not finfo or not finfo.get("filename"):
                return self.redirect("/compta/import")
            fname = os.path.basename(finfo["filename"])
            raw = finfo["data"]
        text = raw.decode("utf-8", "replace") if raw[:4] != b"%PDF" else ""
        if not text.strip():
            text = raw.decode("latin-1", "replace")
        fmt, parsed, errors = compta.parse_mae(text)
        entries, perrors = compta.group_pieces(parsed)
        all_errors = errors + perrors
        db = get_db()
        cur = db.execute(
            "INSERT INTO import_batches (company_id, filename, fmt, nb_lignes, nb_pieces, erreurs, statut, created_at) VALUES (?, ?, ?, ?, ?, ?, 'en attente', ?)",
            (societe, fname, fmt, len(parsed), len(entries), " | ".join(all_errors[:20]), day_offset(0)),
        )
        bid = cur.lastrowid
        for r in parsed:
            db.execute(
                "INSERT INTO import_lines (batch_id, line_no, journal, piece, compte, libelle, montant, sens, date, echeance, societe, erreur) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (bid, r["line_no"], r["journal"], r["piece"], r["compte"], r["libelle"], r["montant"], r["sens"], r["date"], r["echeance"], r["societe"], ""),
            )
        db.commit()
        db.close()
        self.redirect("/compta/import/apercu?batch=" + str(bid))

    def validate_import(self, user, fields):
        bid = fields.get("batch", [""])[0]
        db = get_db()
        batch = db.execute("SELECT * FROM import_batches WHERE id = ?", (bid,)).fetchone()
        if not batch or not self.can_edit_company(user, batch["company_id"]):
            db.close()
            return self.send_html(views.simple_message_page("Interdit", "Lot invalide.", user), status=403)
        lines = db.execute("SELECT * FROM import_lines WHERE batch_id = ? ORDER BY line_no", (bid,)).fetchall()
        entries, errors = compta.group_pieces(compta.import_lines_to_records(lines))
        errs = list(errors)
        for e in entries:
            if not e["équilibrée"]:
                continue
            try:
                compta.post_entry(
                    db,
                    batch["company_id"],
                    e["date"],
                    e["journal"],
                    e["piece"],
                    e["label"],
                    [(l["compte"], l["debit"], l["credit"], l["libelle"]) for l in e["lines"]],
                    source="import",
                    batch_id=batch["id"],
                )
            except ValueError as ve:
                errs.append(str(ve))
        db.execute("UPDATE import_batches SET statut = 'importé', erreurs = ? WHERE id = ?", (" | ".join(errs[:20]), bid))
        db.commit()
        db.close()
        self.redirect("/compta/journal?societe=" + str(batch["company_id"]))

    def regenerer(self, user):
        if user["role"] != "admin":
            return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
        db = get_db()
        compta.rebuild_from_invoices(db)
        db.commit()
        db.close()
        self.redirect("/compta")


def main():
    init_db()
    server = HTTPServer((HOST, PORT), Handler)
    print("AZER Portail disponible sur http://%s:%d  (Ctrl+C pour arrêter)" % (HOST, PORT))
    server.serve_forever()


if __name__ == "__main__":
    main()
