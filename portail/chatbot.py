import re
from datetime import date
from html import escape as _esc


def _scope_company(db, user):
    if user["role"] == "admin":
        return None
    row = db.execute("SELECT company_id FROM employees WHERE user_id = ?", (user["id"],)).fetchone()
    return row["company_id"] if row else None


def recommendations(db, company_id=None):
    today = date.today().strftime("%Y-%m-%d")
    recos = []
    sql = "SELECT t.*, c.name AS company_name, e.name AS employee_name FROM tasks t JOIN companies c ON c.id = t.company_id JOIN employees e ON e.id = t.employee_id WHERE t.status != 'Terminé'"
    params = []
    if company_id:
        sql += " AND t.company_id = ?"
        params.append(company_id)
    tasks = db.execute(sql, params).fetchall()
    overdue = [t for t in tasks if t["due_date"] and t["due_date"] < today]
    today_tasks = [t for t in tasks if t["due_date"] == today]
    for t in overdue[:5]:
        recos.append({"icon": "⚠️", "text": "En retard : « %s » (%s — %s, échéance %s)" % (t["title"], t["company_name"], t["employee_name"], t["due_date"]), "href": "/societe?id=%d#taches" % t["company_id"]})
    for t in today_tasks[:5]:
        recos.append({"icon": "📅", "text": "Aujourd'hui : « %s » (%s — %s)" % (t["title"], t["company_name"], t["employee_name"]), "href": "/societe?id=%d#taches" % t["company_id"]})
    sql_o = "SELECT o.*, c.name AS company_name FROM objectives o JOIN companies c ON c.id = o.company_id"
    params_o = []
    if company_id:
        sql_o += " WHERE o.company_id = ?"
        params_o.append(company_id)
    for o in db.execute(sql_o, params_o).fetchall():
        total = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ?", (o["id"],)).fetchone()["n"]
        done = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ? AND status = 'Terminé'", (o["id"],)).fetchone()["n"]
        pct = int(100 * done / total) if total else 0
        if pct < 50:
            recos.append({"icon": "🎯", "text": "Objectif en retard : « %s » (%s) — avancement %d%%" % (o["label"], o["company_name"], pct), "href": "/societe?id=%d#objectifs" % o["company_id"]})
    sql_i = "SELECT i.*, c.name AS company_name FROM invoices i JOIN companies c ON c.id = i.company_id WHERE i.type = 'emise' AND i.statut IN ('impayée', 'à venir')"
    params_i = []
    if company_id:
        sql_i += " AND i.company_id = ?"
        params_i.append(company_id)
    for inv in db.execute(sql_i, params_i).fetchall():
        recos.append({"icon": "💰", "text": "Facture %s %s — %s (%s, échéance %s)" % (inv["statut"], inv["numero"], inv["company_name"], "%.2f MAD" % inv["ttc"], inv["echeance"] or "?"), "href": "/compta/balance-agee?societe=%d" % inv["company_id"]})
    if not recos:
        recos.append({"icon": "✅", "text": "Rien d'urgent : toutes les tâches sont à jour et aucune facture en attente.", "href": "/calendrier"})
    return recos


def recos_to_html(recos):
    return "\n".join('%s <a href="%s">%s</a>' % (r["icon"], _esc(r["href"], quote=True), _esc(r["text"])) for r in recos)


def answer(message, db, user):
    msg = (message or "").lower()
    company_id = _scope_company(db, user)
    today = date.today().strftime("%Y-%m-%d")

    if any(w in msg for w in ("recommand", "quoi faire", "prioritaire", "suggestion")):
        return "Voici mes recommandations — cliquez sur chaque ligne pour ouvrir sa source :\n" + recos_to_html(recommendations(db, company_id))

    if "mission" in msg or "planning" in msg or "gantt" in msg or "projet" in msg:
        rows = db.execute(
            "SELECT m.*, c.name AS company_name, cl.name AS client_name FROM missions m JOIN companies c ON c.id = m.company_id LEFT JOIN clients cl ON cl.id = m.client_id WHERE m.statut != 'terminée'" + (" AND m.company_id = ?" if company_id else ""),
            (company_id,) if company_id else (),
        ).fetchall()
        if not rows:
            return "Aucune mission en cours. Ajoutez-en une dans l'onglet « Missions » de la page société, puis retrouvez-la dans le planning (Gantt)."
        out = ["Missions en cours :"]
        for m in rows:
            out.append("• « %s » — %s (client : %s) · %s → %s · statut : %s · budget %s MAD" % (m["title"], m["company_name"], m["client_name"] or "—", m["date_debut"] or "?", m["date_fin"] or "?", m["statut"], "{:,.0f}".format(m["budget"]).replace(",", " ")))
        out.append("Planning détaillé (Gantt) : onglet « Planning » de la page de chaque société.")
        return "\n".join(out)

    if "retard" in msg or "urgente" in msg or "en retard" in msg:
        rows = db.execute(
            "SELECT t.*, c.name AS company_name FROM tasks t JOIN companies c ON c.id = t.company_id WHERE t.status != 'Terminé' AND t.due_date < ?" + (" AND t.company_id = ?" if company_id else ""),
            (today, company_id) if company_id else (today,),
        ).fetchall()
        if not rows:
            return "Aucune tâche en retard. Bien joué ! ✅"
        return "Tâches en retard :\n" + "\n".join("• « %s » — %s (échéance %s)" % (t["title"], t["company_name"], t["due_date"]) for t in rows)

    if "aujourd" in msg or "ce jour" in msg or "aujourd'hui" in msg or "jour" in msg:
        rows = db.execute(
            "SELECT t.*, c.name AS company_name, e.name AS employee_name FROM tasks t JOIN companies c ON c.id = t.company_id JOIN employees e ON e.id = t.employee_id WHERE t.status != 'Terminé' AND t.due_date = ?" + (" AND t.company_id = ?" if company_id else ""),
            (today, company_id) if company_id else (today,),
        ).fetchall()
        if not rows:
            return "Aucune tâche prévue aujourd'hui."
        return "Tâches du jour (%s) :\n" % today + "\n".join("• « %s » — %s (%s)" % (t["title"], t["company_name"], t["employee_name"]) for t in rows)

    if "objectif" in msg:
        rows = db.execute(
            "SELECT o.*, c.name AS company_name FROM objectives o JOIN companies c ON c.id = o.company_id" + (" WHERE o.company_id = ?" if company_id else ""),
            (company_id,) if company_id else (),
        ).fetchall()
        out = []
        for o in rows:
            total = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ?", (o["id"],)).fetchone()["n"]
            done = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE objective_id = ? AND status = 'Terminé'", (o["id"],)).fetchone()["n"]
            pct = int(100 * done / total) if total else 0
            out.append("• %s (%s) : %d%% — échéance %s" % (o["label"], o["company_name"], pct, o["deadline"] or "?"))
        return "Avancement des objectifs :\n" + ("\n".join(out) if out else "Aucun objectif défini.")

    if "impay" in msg or "facture" in msg:
        rows = db.execute(
            "SELECT i.*, c.name AS company_name FROM invoices i JOIN companies c ON c.id = i.company_id WHERE i.statut IN ('impayée', 'à venir')" + (" AND i.company_id = ?" if company_id else "") + " ORDER BY i.echeance",
            (company_id,) if company_id else (),
        ).fetchall()
        if not rows:
            return "Aucune facture impayée ni à venir. ✅"
        return "Factures en attente :\n" + "\n".join("• %s %s — %s : %.2f MAD (échéance %s)" % (i["statut"], i["numero"], i["company_name"], i["ttc"], i["echeance"] or "?") for i in rows)

    if any(w in msg for w in ("résumé", "resume", "synthèse", "synthese", "bilan", "kpi")):
        where = " WHERE company_id != 1" + (" AND company_id = ?" if company_id else "")
        params = (company_id,) if company_id else ()
        row = db.execute(
            "SELECT SUM(ca) AS ca, SUM(depenses) AS dep, SUM(tasks_done) AS td, SUM(tasks_total) AS tt FROM kpi_monthly WHERE month = (SELECT MAX(month) FROM kpi_monthly)" + (" AND company_id = ?" if company_id else ""),
            params,
        ).fetchone()
        ca = row["ca"] or 0
        dep = row["dep"] or 0
        benef = ca - dep
        marge = (100 * benef / ca) if ca else 0
        return "Résumé du mois en cours : CA %.0f MAD, dépenses %.0f MAD, bénéfice %.0f MAD (marge %.0f%%), tâches %.0f/%.0f terminées." % (ca, dep, benef, marge, row["td"] or 0, row["tt"] or 0)

    m = re.search(r"soci[ée]t[ée]\s+([a-zà-ÿ0-9 ]{2,30})", msg)
    if m or "société" in msg or "filiale" in msg:
        name = m.group(1).strip() if m else ""
        row = db.execute("SELECT * FROM companies WHERE name LIKE ? LIMIT 1", ("%" + name + "%",)).fetchone() if name else None
        if name and not row:
            return "Je ne trouve pas de société nommée « %s »." % name
        cid = row["id"] if row else company_id
        if cid:
            c = db.execute("SELECT * FROM companies WHERE id = ?", (cid,)).fetchone()
            k = db.execute("SELECT * FROM kpi_monthly WHERE company_id = ? ORDER BY month DESC LIMIT 1", (cid,)).fetchone()
            tasks = db.execute("SELECT COUNT(*) AS n FROM tasks WHERE company_id = ? AND status != 'Terminé'", (cid,)).fetchone()["n"]
            emp = db.execute("SELECT COUNT(*) AS n FROM employees WHERE company_id = ?", (cid,)).fetchone()["n"]
            cli = db.execute("SELECT COUNT(*) AS n FROM clients WHERE company_id = ?", (cid,)).fetchone()["n"]
            return "%s (%s, %s) — CA mois : %.0f MAD, bénéfice : %.0f MAD, %d employés, %d clients, %d tâches ouvertes. Objectif CA : %.0f MAD." % (
                c["name"], c["secteur"], c["ville"], k["ca"] if k else 0, (k["ca"] - k["depenses"]) if k else 0, emp, cli, tasks, c["objectif_ca"],
            )
        names = db.execute("SELECT name FROM companies ORDER BY id").fetchall()
        return "Filiales gérées :\n" + "\n".join("• " + n["name"] for n in names)

    return (
        "Je peux t'aider sur : les tâches du jour (« tâches aujourd'hui »), les retards (« en retard »), "
        "les objectifs (« objectifs »), les factures en attente (« factures impayées »), mes recommandations (« recommande-moi »), "
        "le résumé du mois (« résumé ») ou une société précise (« société AZER Digital »)."
    )
