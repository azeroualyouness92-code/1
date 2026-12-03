import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import charts
import chatbot
import db
import ocr
import views


def _tmp_env(demo=True):
    tmp = tempfile.mkdtemp()
    db.DB_PATH = os.path.join(tmp, "test.db")
    db.UPLOAD_DIR = os.path.join(tmp, "uploads")
    db.init_db()
    if demo:
        import compta

        con = db.get_db()
        db.seed_demo(con)
        compta.rebuild_from_invoices(con)
        con.commit()
        con.close()
    return tmp


def test_hash_and_verify_password():
    salt, digest = db.hash_password("secret123")
    assert digest != "secret123"
    assert db.verify_password("secret123", salt, digest)
    assert not db.verify_password("mauvais", salt, digest)


def test_init_db_seed():
    _tmp_env(demo=False)
    con = db.get_db()
    counts = {t: con.execute("SELECT COUNT(*) AS n FROM " + t).fetchone()["n"] for t in ("users", "companies", "employees", "clients", "objectives", "tasks", "invoices", "kpi_monthly", "documents")}
    assert counts["users"] == 1 and counts["companies"] == 0 and counts["invoices"] == 0 and counts["documents"] == 0, counts
    admin = con.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
    assert admin and admin["role"] == "admin"
    assert con.execute("SELECT COUNT(*) AS n FROM accounts").fetchone()["n"] >= 14
    con.close()
    db.init_db()
    con = db.get_db()
    assert con.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"] == 0
    db.seed_demo(con)
    con.commit()
    counts = {t: con.execute("SELECT COUNT(*) AS n FROM " + t).fetchone()["n"] for t in ("users", "companies", "employees", "clients", "objectives", "tasks", "invoices", "kpi_monthly", "documents")}
    assert counts["companies"] == 15, counts
    assert counts["kpi_monthly"] == 45, counts
    assert counts["documents"] >= 3, counts
    assert counts["invoices"] > 40, counts
    mother = con.execute("SELECT * FROM companies WHERE is_mother = 1").fetchone()
    assert "AZER ADVISERS" in mother["name"]
    assert mother["ice"] == "003378527000026"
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
    assert fields["societe"] == ["2"]
    assert files["file"]["filename"] == "f.txt"
    assert files["file"]["data"] == b"hello"


def test_fmt_mad():
    assert views.fmt_mad(12000) == "12 000,00 MAD"
    assert views.fmt_mad(None) == "—"


def test_compta_seed_and_invoice_entries():
    import compta

    _tmp_env()
    db.init_db()
    con = db.get_db()
    assert con.execute("SELECT COUNT(*) AS n FROM accounts").fetchone()["n"] >= 14
    n_entries = con.execute("SELECT COUNT(*) AS n FROM entries WHERE source = 'facture'").fetchone()["n"]
    assert n_entries > 40, n_entries
    bad = con.execute(
        "SELECT e.id FROM entries e LEFT JOIN (SELECT entry_id, SUM(debit) AS d, SUM(credit) AS c FROM entry_lines GROUP BY entry_id) t ON t.entry_id = e.id WHERE ABS(COALESCE(t.d, 0) - COALESCE(t.c, 0)) > 0.01"
    ).fetchall()
    assert not bad, bad
    inv = con.execute("SELECT * FROM invoices WHERE type = 'emise' AND statut = 'payée' LIMIT 1").fetchone()
    codes = {l["account_code"] for l in con.execute("SELECT l.account_code FROM entry_lines l JOIN entries e ON e.id = l.entry_id WHERE e.invoice_id = ? AND e.journal = 'VTE'", (inv["id"],)).fetchall()}
    assert {"411", "7071", "4441"} <= codes, codes
    assert con.execute("SELECT COUNT(*) AS n FROM entries WHERE invoice_id = ? AND journal = 'BNQ'", (inv["id"],)).fetchone()["n"] == 1
    inv2 = con.execute("SELECT * FROM invoices WHERE type = 'recue' LIMIT 1").fetchone()
    codes2 = {l["account_code"] for l in con.execute("SELECT l.account_code FROM entry_lines l JOIN entries e ON e.id = l.entry_id WHERE e.invoice_id = ? AND e.journal = 'ACH'", (inv2["id"],)).fetchall()}
    assert {"6111", "3441", "401"} <= codes2, codes2
    con.close()


def test_compta_post_entry_balance_validation():
    import compta

    _tmp_env()
    db.init_db()
    con = db.get_db()
    try:
        compta.post_entry(con, 2, "2026-01-15", "OD", "T1", "déséquilibré", [("613", 100, 0, ""), ("5121", 0, 90, "")])
        raise AssertionError("devait lever ValueError")
    except ValueError:
        pass
    eid = compta.post_entry(con, 2, "2026-01-15", "OD", "T2", "ok", [("613", 100, 0, "frais"), ("5121", 0, 100, "banque")])
    con.commit()
    assert con.execute("SELECT COUNT(*) AS n FROM entry_lines WHERE entry_id = ?", (eid,)).fetchone()["n"] == 2
    con.close()


def test_compta_reports():
    import compta

    _tmp_env()
    db.init_db()
    con = db.get_db()
    m = db.month_str(0)
    bal = compta.balance(con, 2, m)
    assert bal
    assert abs(round(sum(r["d"] for r in bal), 2) - round(sum(r["c"] for r in bal), 2)) <= 0.01
    t = compta.tva(con, 2, m)
    assert set(t) == {"collectee", "recuperable", "due"}
    c = compta.cpc(con, 2, m)
    assert c["resultat"] == round(c["produits"] - c["charges"], 2)
    ca = compta.ca_mois(con, 2, m)
    direct = con.execute("SELECT COALESCE(SUM(ht), 0) AS s FROM invoices WHERE company_id = 2 AND type = 'emise' AND date LIKE ?", (m + "-%",)).fetchone()["s"]
    assert ca == direct
    g = compta.balance(con, None, m, consolidate=True)
    assert abs(round(sum(r["d"] for r in g), 2) - round(sum(r["c"] for r in g), 2)) <= 0.01
    j = compta.journal(con, 2, m)
    assert j and all("lines" in e for e in j)
    assert compta.grand_livre(con, "411", 2, m) is not None
    assert isinstance(compta.balance_agee(con, 2), list)
    assert isinstance(compta.tresorerie(con, 2), float)
    con.close()


def test_parse_mae_delimited():
    import compta

    text = (
        "Journal|Pièce|Compte|Libellé|Débit|Crédit|Date|Échéance\n"
        "VTE|F100|411|Client A|12000,00||15/01/2026|15/02/2026\n"
        "VTE|F100|7071|Prestation conseil||10000,00|15/01/2026|15/02/2026\n"
        "VTE|F100|4441|TVA 20%||2000,00|15/01/2026|15/02/2026\n"
        "ACH|F101|6111|Achat fournitures|5000,00||20/01/2026|\n"
        "ACH|F101|3441|TVA récupérable|1000,00||20/01/2026|\n"
        "ACH|F101|401|Fournisseur B||6000,00|20/01/2026|\n"
    )
    fmt, parsed, errors = compta.parse_mae(text)
    assert fmt == "delimite"
    assert len(parsed) == 6
    assert parsed[0]["compte"] == "411"
    assert parsed[0]["debit"] == 12000.0
    assert parsed[1]["credit"] == 10000.0
    assert parsed[0]["date"] == "2026-01-15"
    assert parsed[0]["echeance"] == "2026-02-15"
    entries, perrors = compta.group_pieces(parsed)
    assert len(entries) == 2 and not perrors, perrors
    assert all(e["équilibrée"] for e in entries)


def test_parse_mae_positional_i7():
    import compta

    text = (
        "AZER TRAVAUX\n"
        "VTE F200 411 Client Beta Facture conseil 24000.00 D 150126\n"
        "VTE F200 7071 Prestations 20000.00 C 150126\n"
        "VTE F200 4441 TVA 4000.00 C 150126\n"
    )
    fmt, parsed, errors = compta.parse_mae(text)
    assert fmt == "positionnel"
    assert len(parsed) == 3, parsed
    entries, perrors = compta.group_pieces(parsed)
    assert not perrors, perrors
    assert entries[0]["équilibrée"]


def test_parse_mae_montant_sens():
    import compta

    text = "Journal;Pièce;Compte;Libellé;Montant;Sens;Date\nOD;P1;613;Frais divers;1500,50;D;03/02/2026\nOD;P1;5121;Banque;1500,50;C;03/02/2026\n"
    fmt, parsed, errors = compta.parse_mae(text)
    assert fmt == "delimite"
    entries, perrors = compta.group_pieces(parsed)
    assert len(entries) == 1 and entries[0]["équilibrée"], perrors
    assert parsed[0]["debit"] == 1500.5 and parsed[1]["credit"] == 1500.5


def test_import_lines_to_records():
    import compta

    recs = compta.import_lines_to_records([{"montant": 100.0, "sens": "C"}, {"montant": 50.0, "sens": "D"}])
    assert recs[0]["credit"] == 100.0 and recs[0]["debit"] == 0.0
    assert recs[1]["debit"] == 50.0 and recs[1]["credit"] == 0.0


def test_norm_date_amount():
    import compta

    assert compta.norm_date("15/01/2026") == "2026-01-15"
    assert compta.norm_date("150126") == "2026-01-15"
    assert compta.norm_date("01-02-2026") == "2026-02-01"
    assert compta.norm_date("") == ""
    assert compta.parse_amount("12 000,00") == 12000.0
    assert compta.parse_amount("abc") == 0.0


def test_compta_detail_and_traceability():
    import compta

    _tmp_env()
    db.init_db()
    con = db.get_db()
    m = db.month_str(0)
    rows, total = compta.invoices_detail(con, 2, m, "emise")
    assert rows and total > 0
    assert all(r["type"] == "emise" and r["company_name"] for r in rows)
    rows_g, total_g = compta.invoices_detail(con, None, m, "emise", consolidate=True)
    assert rows_g and total_g > 0
    mother_names = {r["company_name"] for r in rows_g}
    assert not any("ADVISERS" in n for n in mother_names), mother_names
    agee = compta.balance_agee(con, 2)
    assert all("company_id" in r and "document_id" in r for r in agee)
    con.close()


def test_views_traceability_render():
    import compta

    _tmp_env()
    db.init_db()
    con = db.get_db()
    user = {"username": "admin", "role": "admin", "company_id": None}
    m = db.month_str(0)
    totals = {"ca": 1000, "dep": 400, "benefice": 600, "marge": 60, "tasks_done": 2, "tasks_total": 5, "creances": 500}
    rows = [{"id": 2, "name": "AZER Digital", "secteur": "IT", "ville": "Rabat", "ca": 1000, "dep": 400, "benef": 600, "marge": 60, "objectif_ca": 2000, "obj_pct": 50, "td": 2, "tt": 5, "is_mother": 0, "logo": ""}]
    h = views.dashboard_html(user, totals, rows, "<svg></svg>", "<svg></svg>", "<svg></svg>", [], "", "")
    assert 'href="/compta/detail-ca?societe=groupe"' in h
    assert 'href="/compta/detail-ca?societe=2"' in h
    assert 'href="/compta/balance-agee"' in h
    ent = compta.journal(con, 2, m)
    for e in ent:
        e["src_link"] = "lien-source"
    h = views.entries_table_html(ent, limit=3)
    assert "<th>Source</th>" in h and "lien-source" in h
    h = views.balance_table_html(compta.balance(con, 2, m), "2", m)
    assert "/compta/grand-livre?societe=2" in h and "compte=411" in h
    h = views.tva_html_body(compta.tva(con, 2, m), "2", m)
    assert "detail-ca" in h and "detail-depenses" in h and "grand-livre" in h
    drows, dtotal = compta.invoices_detail(con, 2, m, "recue")
    h = views.detail_table_html(drows, dtotal)
    assert "Total HT" in h and "source" in h
    h = views.agee_html_body(compta.balance_agee(con, 2))
    assert "/societe?id=" in h
    body = views.compta_overview_body({
        "ca": 1, "depenses": 2, "resultat": 3, "tva_due": 4, "banque": 5,
        "chart_ca": "<svg></svg>", "chart_res": "<svg></svg>", "last_entries": "<table></table>",
        "societe": "groupe", "mois": m,
    })
    assert '<a class="stat" href="/compta/detail-ca?societe=groupe' in body
    assert '<a class="stat" href="/compta/grand-livre?societe=groupe&compte=5121">' in body
    con.close()


def test_v4_missions_juridique_gantt():
    import charts

    _tmp_env()
    db.init_db()
    con = db.get_db()
    assert con.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()["value"] == "4"
    assert con.execute("SELECT COUNT(*) AS n FROM missions").fetchone()["n"] >= 5
    assert con.execute("SELECT COUNT(*) AS n FROM tasks WHERE mission_id IS NOT NULL").fetchone()["n"] >= 10
    assert con.execute("SELECT COUNT(*) AS n FROM documents WHERE categorie LIKE 'juridique%'").fetchone()["n"] >= 3
    m = db.month_str(0)
    missions = []
    for r in con.execute("SELECT * FROM missions WHERE company_id = 2").fetchall():
        tasks = con.execute("SELECT title, status, due_date FROM tasks WHERE mission_id = ? AND due_date LIKE ?", (r["id"], m + "-%")).fetchall()
        missions.append(dict(r, tasks=[dict(t) for t in tasks], pct=33))
    svg = charts.gantt_chart(missions, m, db.day_offset(0))
    assert svg.startswith("<svg") and "<rect" in svg and "AUJOURD" in svg.upper()
    svg2 = charts.gantt_chart([], "2020-01", "2020-01-15")
    assert "Aucune mission" in svg2
    con.close()


def test_v4_company_render():
    import charts

    _tmp_env()
    db.init_db()
    con = db.get_db()
    user = {"username": "admin", "role": "admin", "company_id": None}
    c = con.execute("SELECT * FROM companies WHERE id = 2").fetchone()
    missions = [dict(m, client_name=None, total=3, done=1, pct=33) for m in con.execute("SELECT * FROM missions WHERE company_id = 2").fetchall()]
    tasks = con.execute("SELECT t.*, e.name AS employee_name, o.label AS obj_label, mi.title AS mission_label FROM tasks t JOIN employees e ON e.id = t.employee_id LEFT JOIN objectives o ON o.id = t.objective_id LEFT JOIN missions mi ON mi.id = t.mission_id WHERE t.company_id = 2").fetchall()
    juridique = con.execute("SELECT * FROM documents WHERE company_id = 2 AND categorie LIKE 'juridique%'").fetchall()
    gantt = charts.gantt_chart(missions, db.month_str(0), db.day_offset(0))
    h = views.company_html(user, c, [], "<svg></svg>", [], [], tasks, [], [], [], True, missions, juridique, gantt, db.month_str(0), "2026-10", "2026-12")
    assert 'id="missions"' in h and 'id="planning"' in h and 'id="juridique"' in h
    assert "/mission/nouvelle" in h and "/juridique/upload" in h and 'name="mission"' in h
    assert "/mission/statut" in h and "/mission/supprimer" in h
    assert "<svg" in h and "juridique — " in h or "Contrat" in h
    con.close()


def test_chatbot_missions():
    _tmp_env()
    db.init_db()
    con = db.get_db()
    user = {"id": 1, "role": "admin", "username": "admin", "company_id": None}
    r = chatbot.answer("quelles sont les missions en cours ?", con, user)
    assert "Missions en cours" in r and "Planning" in r
    con.close()


def test_recommendations_suivables():
    _tmp_env()
    db.init_db()
    con = db.get_db()
    recos = chatbot.recommendations(con, None)
    assert recos and all(isinstance(r, dict) and r["href"].startswith("/") and r["text"] for r in recos), recos[:2]
    user = {"id": 1, "role": "admin", "username": "admin", "company_id": None}
    r = chatbot.answer("recommande-moi quoi faire aujourd'hui", con, user)
    assert "<a href=" in r and "recommandations" in r.lower()
    h = views.calendar_html(user, 2026, 11, {"today": db.day_offset(0), "cells": []}, recos, "2026-10", "2026-12")
    assert '<a class="reco" href="/' in h
    h = views.recos_panel_html(recos)
    assert "Recommandations" in h and "<a " in h
    con.close()


def test_search_and_simple_tabs():
    import re as _re

    _tmp_env()
    db.init_db()
    con = db.get_db()
    user = {"username": "admin", "role": "admin", "company_id": None}
    groups = [("Sociétés", [("/societe?id=2", "AZER <mark>Travaux</mark>", "BTP · Kénitra")]), ("Tâches", [])]
    h = views.search_html(user, "travaux", groups)
    assert "Résultats pour" in h and '<a class="reco" href="/societe?id=2"' in h and "<mark>" in h
    h = views.search_html(user, "zzzzrien", [("Sociétés", [])])
    assert "Aucun résultat" in h
    h = views.page("x", "<main></main>", user)
    assert 'action="/recherche"' in h and 'name="q"' in h, "pas de recherche dans la nav"
    c = con.execute("SELECT * FROM companies WHERE id = 2").fetchone()
    h = views.company_html(user, c, [], "<svg></svg>", [], [], [], [], [], [], True, [], [], "<svg></svg>", db.month_str(0), "2026-11", "2027-01")
    tabs = _re.findall(r'<a href="#[a-z]+">[^<]+</a>', h)
    assert len(tabs) == 6, tabs
    assert 'id="missions"' in h and 'id="juridique"' in h and 'id="planning"' in h
    con.close()


def test_start_page_vierge():
    _tmp_env(demo=False)
    con = db.get_db()
    assert con.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"] == 0
    user = {"username": "admin", "role": "admin", "company_id": None}
    h = views.start_html(user)
    assert "Par où commencer" in h and "/societe/nouvelle" in h and "ajouter_employe.py" in h and "admin123" in h
    con.close()


def test_hub_portail():
    _tmp_env()
    con = db.get_db()
    user = {"id": 1, "username": "admin", "role": "admin", "company_id": None}
    rows = []
    for c in con.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall():
        rows.append(dict(c, ca=1000, open_t=2, late=1, imp_n=1, missions=1, docs=3))
    h = views.hub_html(user, rows)
    assert h.count('class="hub-card') == 15, h.count('class="hub-card')
    assert 'hub-card mother' in h and "Société mère" in h
    assert h.index("AZER ADVISERS") < h.index("AZER Travaux"), "mère en premier"
    assert "/societe?id=2" in h
    nav = views.nav_html(user)
    assert 'href="/portail"' in nav and "nav-switch" in nav and "Changer de société" in nav
    nav2 = views.nav_html({"username": "x", "role": "employe", "company_id": 2, "id": 9})
    assert 'href="/portail"' not in nav2 and "nav-switch" not in nav2
    con.close()


def test_views_compta_render():
    import compta

    _tmp_env()
    db.init_db()
    con = db.get_db()
    user = {"username": "admin", "role": "admin", "company_id": None}
    companies = con.execute("SELECT * FROM companies ORDER BY is_mother DESC, name").fetchall()
    m = db.month_str(0)
    body = views.compta_overview_body({
        "ca": 1000, "depenses": 200, "resultat": 800, "tva_due": 160, "banque": 5000,
        "chart_ca": charts.bar_chart([("a", 1)]), "chart_res": charts.bar_chart([("b", 2)]),
        "last_entries": views.entries_table_html(compta.journal(con, 2, m), limit=5),
    })
    page = views.compta_page(user, "Vue d'ensemble", "Vue d'ensemble", "groupe", m, "/compta", companies, body, True)
    assert "compta-nav" in page and "pico.min.css" in page and "Groupe consolidé" in page
    h = views.ecriture_form_html(user, companies, "2", con.execute("SELECT * FROM accounts ORDER BY code").fetchall())
    assert "/compta/ecriture" in h and "addLine" in h
    h = views.import_preview_html(user, {"id": 1, "filename": "x.mae", "fmt": "delimite"}, [{"date": "2026-01-15", "journal": "VTE", "piece": "F1", "label": "l", "lines": [], "debit": 1, "credit": 1, "équilibrée": True}], [])
    assert "Valider et écrire au journal" in h
    c = con.execute("SELECT * FROM companies WHERE id = 1").fetchone()
    h = views.societe_edit_html(user, c)
    assert "ICE" in h and "RIB" in h and "/societe/editer" in h
    con.close()
