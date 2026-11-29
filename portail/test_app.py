import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app


def test_hash_and_verify_password():
    salt, digest = app.hash_password("secret123")
    assert digest != "secret123"
    assert app.verify_password("secret123", salt, digest)
    assert not app.verify_password("mauvais", salt, digest)


def test_init_db_cree_le_schema_et_les_donnees():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.remove(path)
    old = app.DB_PATH
    app.DB_PATH = path
    try:
        app.init_db()
        db = app.get_db()
        assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM companies").fetchone()[0] == 3
        assert db.execute("SELECT COUNT(*) FROM employees").fetchone()[0] == 6
        assert db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 12
        row = db.execute("SELECT salt, password_hash FROM users WHERE username = 'admin'").fetchone()
        assert app.verify_password("admin123", row["salt"], row["password_hash"])
        db.close()
        app.init_db()
        db = app.get_db()
        assert db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 12
        db.close()
    finally:
        app.DB_PATH = old
        if os.path.exists(path):
            os.remove(path)


def _sample():
    companies = [{"id": 1, "name": "Alpha"}, {"id": 2, "name": "Beta"}]
    employees = [{"id": 1, "company_id": 1, "name": "Nadia", "role": "Chef de projet", "email": "nadia@alpha.fr"}]
    tasks = [{"company_id": 1, "employee_id": 1, "title": "Tâche A", "description": "d", "status": "Terminé", "due_date": "2026-01-10", "updated_at": "2026-01-05", "company_name": "Alpha", "employee_name": "Nadia"}]
    user = {"username": "admin", "role": "admin"}
    return user, companies, employees, tasks


def test_login_html():
    html = app.login_html()
    assert html.startswith("<!DOCTYPE html>")
    assert 'name="password"' in html
    assert "login-grid" in html
    assert "Se connecter" in html


def test_dashboard_html_avec_filtre():
    user, companies, employees, tasks = _sample()
    html = app.dashboard_html(user, companies, employees, tasks, "", "", "")
    assert "Tout le travail de vos sociétés" in html
    assert "Tâche A" in html
    assert "badge done" in html
    assert "Alpha" in html and "Beta" in html
    html_f = app.dashboard_html(user, companies, employees, tasks, "2", "", "")
    tbody = html_f.split("<tbody>")[1].split("</tbody>")[0]
    assert "Tâche A" not in tbody
    assert "Aucune tâche" in tbody


def test_company_html():
    user, companies, employees, tasks = _sample()
    html = app.company_html(user, companies[0], employees, tasks)
    assert "Alpha" in html
    assert "Nadia" in html
    assert "Travail effectué" in html
    assert "Tâche A" in html


def test_compte_form_html_avec_erreur():
    user, companies, _, _ = _sample()
    html = app.compte_form_html(user, companies, "Erreur de test", {"username": ["bob"], "societe": ["2"]})
    assert "Erreur de test" in html
    assert 'value="bob"' in html
    assert 'value="2" selected' in html
    assert "form-card" in html
