import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import charts
import chatbot
import db
import ocr
import views


def _tmp_env():
    tmp = tempfile.mkdtemp()
    db.DB_PATH = os.path.join(tmp, "test.db")
    db.UPLOAD_DIR = os.path.join(tmp, "uploads")
    return tmp


def test_hash_and_verify_password():
    salt, digest = db.hash_password("secret123")
    assert digest != "secret123"
    assert db.verify_password("secret123", salt, digest)
    assert not db.verify_password("mauvais", salt, digest)


def test_init_db_seed():
    _tmp_env()
    db.init_db()
    con = db.get_db()
    counts = {t: con.execute("SELECT COUNT(*) AS n FROM " + t).fetchone()["n"] for t in ("users", "companies", "employees", "clients", "objectives", "tasks", "invoices", "kpi_monthly", "documents")}
    assert counts["companies"] == 15, counts
    assert counts["kpi_monthly"] == 45, counts
    assert counts["documents"] >= 3, counts
    assert counts["invoices"] > 40, counts
    mother = con.execute("SELECT * FROM companies WHERE is_mother = 1").fetchone()
    assert "AZER ADVISERS" in mother["name"]
    assert mother["ice"] == "003378527000026"
    con.close()
    db.init_db()
    con = db.get_db()
    assert con.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"] == 15
    con.close()


def test_charts_svg():
    svg = charts.bar_chart([("A", 10), ("B", 5)])
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert "<rect" in svg
    d = charts.donut_chart([("x", 3, "#000000"), ("y", 1, "#111111")])
    assert "<circle" in d
    line = charts.line_chart([("s", [1, 2, 3], "#000000")], ["a", "b", "c"])
    assert "<polyline" in line
    p = charts.progress_bar(50)
    assert "width:50%" in p


def test_ocr_parse_sample():
    fields = ocr.parse_invoice(ocr.INVOICE_SAMPLE_TEXT)
    assert fields["numero"] == "2025-0147"
    assert fields["date"] == "2025-10-12"
    assert fields["fournisseur"] == "ATLAS BUREAUTIQUE SARL"
    assert fields["ht"] == 10000.0
    assert fields["tva"] == 2000.0
    assert fields["ttc"] == 12000.0
    assert fields["echeance"] == "2025-11-30"
    assert fields["tva_rate"] == "20"


def test_ocr_pdf_roundtrip():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "facture.pdf")
    ocr.make_demo_invoice_pdf(path)
    text = ocr.extract_text(path)
    assert "2025-0147" in text
    fields = ocr.parse_invoice(text)
    assert fields["ttc"] == 12000.0


def test_chatbot_answers():
    _tmp_env()
    db.init_db()
    con = db.get_db()
    user = {"id": 1, "role": "admin", "username": "admin", "company_id": None}
    r = chatbot.answer("recommande-moi quoi faire aujourd'hui", con, user)
    assert isinstance(r, str) and len(r) > 10
    r2 = chatbot.answer("tâches aujourd'hui", con, user)
    assert "Tâches du jour" in r2 or "Aucune tâche" in r2
    r3 = chatbot.answer("résumé du mois", con, user)
    assert "MAD" in r3
    r4 = chatbot.answer("société AZER Digital", con, user)
    assert "AZER Digital" in r4
    con.close()


def test_views_render():
    user = {"username": "admin", "role": "admin", "company_id": None}
    h = views.login_html()
    assert "login-grid" in h and "/static/pico.min.css" in h
    totals = {"ca": 1000, "dep": 400, "benefice": 600, "marge": 60, "tasks_done": 2, "tasks_total": 5, "creances": 500}
    rows = [{"id": 2, "name": "AZER Digital", "secteur": "IT", "ville": "Rabat", "ca": 1000, "dep": 400, "benef": 600, "marge": 60, "objectif_ca": 2000, "obj_pct": 50, "td": 2, "tt": 5, "is_mother": 0}]
    h = views.dashboard_html(user, totals, rows, "<svg></svg>", "<svg></svg>", "<svg></svg>", ["alerte test"], "", "")
    assert "AZER Digital" in h and "Bénéfice du mois" in h and "pico.min.css" in h
    h = views.chat_html(user)
    assert "chat-box" in h and "/chat/message" in h


def test_multipart_parser():
    import app

    boundary = "----xyz"
    body = (
        b"------xyz\r\nContent-Disposition: form-data; name=\"societe\"\r\n\r\n2\r\n"
        b"------xyz\r\nContent-Disposition: form-data; name=\"file\"; filename=\"f.txt\"\r\nContent-Type: text/plain\r\n\r\nhello\r\n"
        b"------xyz--\r\n"
    )
    fields, files = app.parse_multipart(body, "multipart/form-data; boundary=----xyz")
    assert fields["societe"] == "2"
    assert files["file"]["filename"] == "f.txt"
    assert files["file"]["data"] == b"hello"


def test_fmt_mad():
    assert views.fmt_mad(12000) == "12 000,00 MAD"
    assert views.fmt_mad(None) == "—"
