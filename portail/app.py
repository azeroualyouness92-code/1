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
import ocr
import views
from db import (
    DB_PATH,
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
            fields[name.group(1)] = data.decode("utf-8", "replace")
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
        return user["role"] == "responsable" and user.get("company_id") == int(cid)

    def in_scope(self, user, cid):
        if user["role"] == "admin":
            return True
        return user.get("company_id") == int(cid)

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
        if path == "/societe":
            return self.render_company(user, query)
        if path == "/calendrier":
            return self.render_calendar(user, query)
        if path == "/documents":
            return self.render_documents(user, query)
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
        return self.redirect("/")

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
        db.commit()
        db.close()
        self.redirect("/", [("Set-Cookie", "session=" + token + "; HttpOnly; Path=/; SameSite=Lax")])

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
        db.execute(
            "INSERT INTO companies (name, secteur, ville, ice, is_mother, objectif_ca) VALUES (?, ?, ?, ?, 0, ?)",
            (name, body.get("secteur", [""])[0].strip(), body.get("ville", [""])[0].strip(), body.get("ice", [""])[0].strip(), to_float(body.get("objectif_ca", ["0"])[0])),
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
            "INSERT INTO tasks (company_id, employee_id, objective_id, title, description, status, due_date, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                societe,
                body.get("employe", [""])[0] or db.execute("SELECT id FROM employees WHERE company_id = ? LIMIT 1", (societe,)).fetchone()["id"],
                body.get("objectif", [""])[0] or None,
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

    def delete_document(self, user, fields):
        if user["role"] != "admin":
            return self.send_html(views.simple_message_page("Interdit", "Réservé à l'administrateur.", user), status=403)
        did = fields.get("id", [""])[0]
        db = get_db()
        row = db.execute("SELECT * FROM documents WHERE id = ?", (did,)).fetchone()
        if row:
            try:
                os.remove(os.path.join(UPLOAD_DIR, row["stored_name"]))
            except OSError:
                pass
            db.execute("DELETE FROM documents WHERE id = ?", (did,))
            db.execute("UPDATE invoices SET document_id = NULL WHERE document_id = ?", (did,))
            db.commit()
        db.close()
        self.redirect("/documents")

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

    def dashboard_ctx(self, companies):
        db = get_db()
        month = db.execute("SELECT MAX(month) FROM kpi_monthly").fetchone()[0] or month_str(0)
        rows = []
        for c in companies:
            k = db.execute("SELECT * FROM kpi_monthly WHERE company_id = ? AND month = ?", (c["id"], month)).fetchone()
            ca = k["ca"] if k else 0
            dep = k["depenses"] if k else 0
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
            alerts.append("Facture émise impayée : %s — %s — %.2f MAD (échéance %s)" % (i["numero"], i["cn"], i["ttc"], i["echeance"] or "?"))
        a_venir = db.execute("SELECT COUNT(*) AS n FROM invoices WHERE statut='à venir'").fetchone()["n"]
        if a_venir:
            alerts.append("%d facture(s) à venir ce mois-ci." % a_venir)
        late = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE status != 'Terminé' AND due_date < ?", (day_offset(0),)).fetchone()["n"]
        if late:
            alerts.append("%d tâche(s) en retard." % late)
        chart_benef = charts.bar_chart([(r["name"], r["benef"]) for r in filiales], color="#14171c")
        all_tasks = db.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status").fetchall()
        donut = charts.donut_chart([(s["status"], s["n"], c) for s, c in zip(all_tasks, ["#b97a0a", "#1d4ed8", "#177a4c"])])
        months = db.execute("SELECT DISTINCT month FROM kpi_monthly ORDER BY month DESC LIMIT 3").fetchall()
        months = sorted(m["month"] for m in months)
        series = []
        for m in months:
            v = db.execute("SELECT COALESCE(SUM(ca),0) AS s FROM kpi_monthly k JOIN companies c ON c.id=k.company_id WHERE k.month=? AND c.is_mother=0", (m,)).fetchone()["s"]
            series.append(v)
        chart_line = charts.line_chart([("CA groupe", series, "#14171c")], [month_label(m) for m in months])
        db.close()
        return totals, rows, chart_benef, donut, chart_line, alerts

    def render_dashboard(self, user):
        db = get_db()
        companies = db.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()
        db.close()
        totals, rows, chart_benef, donut, chart_line, alerts = self.dashboard_ctx(companies)
        self.send_html(views.dashboard_html(user, totals, rows, chart_benef, donut, chart_line, alerts, views.societe_form_html(), views.kpi_form_html(companies)))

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
            "SELECT t.*, e.name AS employee_name, o.label AS obj_label FROM tasks t JOIN employees e ON e.id = t.employee_id LEFT JOIN objectives o ON o.id = t.objective_id WHERE t.company_id = ? ORDER BY t.due_date, t.id",
            (cid,),
        ).fetchall()
        objectives = []
        for o in db.execute("SELECT * FROM objectives WHERE company_id = ? ORDER BY id", (cid,)).fetchall():
            ot = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ?", (o["id"],)).fetchone()["n"]
            od = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ? AND status = 'Terminé'", (o["id"],)).fetchone()["n"]
            objectives.append(dict(o, total=ot, done=od, pct=int(100 * od / ot) if ot else 0))
        invoices = db.execute("SELECT * FROM invoices WHERE company_id = ? ORDER BY date DESC, id DESC", (cid,)).fetchall()
        docs = db.execute("SELECT * FROM documents WHERE company_id = ? OR company_id IS NULL ORDER BY uploaded_at DESC", (cid,)).fetchall()
        db.close()
        can_edit = self.can_edit_company(user, cid)
        self.send_html(views.company_html(user, c, kpis, chart_line, employees, clients, tasks, objectives, invoices, docs, can_edit))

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


def main():
    init_db()
    server = HTTPServer((HOST, PORT), Handler)
    print("AZER Portail disponible sur http://%s:%d  (Ctrl+C pour arrêter)" % (HOST, PORT))
    server.serve_forever()


if __name__ == "__main__":
    main()
