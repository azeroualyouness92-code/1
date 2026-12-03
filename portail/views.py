import html
from db import CATEGORIES_JURIDIQUES, STATUTS_FACTURES, STATUTS_MISSIONS, STATUTS_TACHES, month_label


def esc(value):
    return html.escape("" if value is None else str(value))


def fmt_mad(v):
    if v is None:
        return "—"
    s = "{:,.2f}".format(float(v))
    s = s.replace(",", " ").replace(".", ",")
    return s + " MAD"


def fmt_size(n):
    n = int(n or 0)
    if n >= 1024 * 1024:
        return "%.1f Mo" % (n / 1024 / 1024)
    if n >= 1024:
        return "%.1f Ko" % (n / 1024)
    return "%d o" % n


CSS = """
:root {
  --bg: #f6f4ef; --surface: #ffffff; --ink: #14171c; --muted: #6f6a5e; --border: #e8e4d9;
  --accent: #c9f24b; --green: #177a4c; --blue: #1d4ed8; --amber: #92600a; --red: #b42318;
  --pico-background-color: #f6f4ef;
  --pico-color: #14171c;
  --pico-muted-color: #6f6a5e;
  --pico-card-background-color: #ffffff;
  --pico-card-border-color: #e8e4d9;
  --pico-primary: #14171c;
  --pico-primary-background: #14171c;
  --pico-primary-inverse: #ffffff;
  --pico-primary-hover-background: #000000;
  --pico-border-radius: 0.9rem;
  --pico-form-element-background-color: #ffffff;
  --pico-form-element-border-color: #e8e4d9;
  --pico-form-element-color: #14171c;
  --pico-table-border-color: #e8e4d9;
}
* { box-sizing: border-box; }
body { background: var(--bg); color: var(--ink); font-family: Inter, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 0 24px; }
h1 { font-size: 40px; line-height: 1.06; letter-spacing: -0.03em; margin: 16px 0 12px; font-weight: 750; }
h2 { font-size: 19px; letter-spacing: -0.01em; margin: 0 0 14px; font-weight: 650; }
article.panel { background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 22px; margin-bottom: 22px; box-shadow: none; }
.nav { position: sticky; top: 0; z-index: 10; background: rgba(246,244,239,.88); backdrop-filter: blur(10px); border-bottom: 1px solid var(--border); }
.nav-in { display: flex; align-items: center; justify-content: space-between; height: 64px; gap: 16px; }
.logo { display: flex; align-items: center; gap: 10px; font-weight: 750; text-decoration: none; font-size: 16px; color: var(--ink); }
.logo-mark { display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 30px; border-radius: 9px; background: var(--ink); color: var(--accent); font-size: 12px; font-weight: 800; }
.nav-links { display: flex; gap: 18px; flex-wrap: wrap; }
.nav-links a { text-decoration: none; color: var(--muted); font-size: 14px; font-weight: 550; }
.nav-links a:hover { color: var(--ink); }
.nav-right { display: flex; align-items: center; gap: 10px; }
.user { font-size: 13px; color: var(--muted); margin-right: 4px; }
.hub-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 14px; }
.hub-card { display: block; border: 1px solid var(--border); border-radius: 16px; background: var(--surface); padding: 16px 18px; text-decoration: none; color: inherit; transition: transform .12s, border-color .12s; }
.hub-card:hover { transform: translateY(-2px); border-color: var(--ink); }
.hub-card.mother { border: 2px solid var(--ink); background: linear-gradient(180deg, #fbfaf6, var(--surface)); }
.hub-name { font-weight: 750; font-size: 16.5px; margin: 4px 0 2px; }
.hub-stats { display: flex; flex-wrap: wrap; gap: 6px 14px; margin-top: 10px; font-size: 12px; color: var(--muted); }
.hub-stats strong { color: var(--ink); }
.nav-switch { padding: 6px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); font-size: 12.5px; max-width: 190px; }
.nav-search input { width: 230px; padding: 7px 12px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); font-size: 13px; }
.nav-search input:focus { outline: 2px solid var(--accent); border-color: var(--ink); }
mark { background: var(--accent); border-radius: 3px; padding: 0 1px; }
.btn { display: inline-block; padding: 9px 16px; border-radius: 999px; font-size: 14px; font-weight: 600; text-decoration: none; cursor: pointer; border: 1px solid var(--border); background: var(--surface); color: var(--ink); font-family: inherit; }
.btn-primary { background: var(--ink); color: #fff; border-color: var(--ink); }
.btn-primary:hover { background: #000; color: #fff; }
.btn-small { padding: 5px 12px; font-size: 12px; }
.hero { padding: 60px 0 32px; }
.eyebrow { display: inline-block; background: var(--accent); color: var(--ink); font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: .08em; padding: 6px 14px; border-radius: 999px; }
.sub { font-size: 16px; color: var(--muted); max-width: 620px; line-height: 1.6; margin: 0; }
.hero-actions { display: flex; gap: 12px; margin-top: 22px; flex-wrap: wrap; }
.stats { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 8px 0 24px; }
.stat { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 16px; }
.stat .num { font-size: 26px; font-weight: 750; letter-spacing: -0.02em; }
.stat .lbl { color: var(--muted); font-size: 12px; margin-top: 3px; font-weight: 550; }
a.stat { color: inherit; text-decoration: none; display: block; }
a.stat:hover { border-color: var(--ink); }
td a { color: inherit; }
.src { font-size: 12px; white-space: nowrap; }
.panel-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14px; gap: 10px; flex-wrap: wrap; }
.filters { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.tabs { display: flex; gap: 14px; flex-wrap: wrap; margin: 18px 0 22px; }
.tabs a { font-size: 13px; font-weight: 600; color: var(--muted); text-decoration: none; border-bottom: 2px solid transparent; padding-bottom: 3px; }
.tabs a:hover { color: var(--ink); border-color: var(--ink); }
table { font-size: 13.5px; }
th { font-size: 10.5px; text-transform: uppercase; letter-spacing: .07em; color: var(--muted); }
td, th { padding: 9px 10px; }
.badge { display: inline-block; padding: 3px 11px; border-radius: 999px; font-size: 11.5px; font-weight: 650; white-space: nowrap; }
.todo { background: #f7ecd2; color: var(--amber); }
.doing { background: #e2e9fd; color: var(--blue); }
.done { background: #dcf2e3; color: var(--green); }
.st-payee { background: #dcf2e3; color: var(--green); }
.st-impayee { background: #fdecea; color: var(--red); }
.st-a-venir, .st-emise { background: #e2e9fd; color: var(--blue); }
.st-brouillon { background: #efede6; color: var(--muted); }
.muted { color: var(--muted); font-size: 12.5px; }
.error { color: var(--red); background: #fdecea; border: 1px solid #f5c6c0; padding: 10px 14px; border-radius: 12px; font-size: 14px; }
.alert { border: 1px solid #f0c9c4; background: #fdecea; color: var(--red); border-radius: 12px; padding: 10px 14px; font-size: 13.5px; margin-bottom: 8px; }
a.alert { display: block; color: inherit; text-decoration: none; }
a.alert:hover { border-color: var(--red); }
.chip { display: inline-block; background: var(--bg); border: 1px solid var(--border); border-radius: 999px; padding: 4px 11px; font-size: 11.5px; font-weight: 600; color: var(--muted); }
.chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
.companies { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.company { display: block; background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 16px; text-decoration: none; color: inherit; transition: transform .12s ease, border-color .12s ease; }
.company:hover { border-color: var(--ink); transform: translateY(-2px); }
.company .cname { font-weight: 650; font-size: 15px; letter-spacing: -0.01em; }
.company .mothers { background: var(--accent); }
.chart-card { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 16px; }
.chart-card h3 { font-size: 13px; margin: 0 0 10px; color: var(--muted); font-weight: 650; text-transform: uppercase; letter-spacing: .06em; }
.two-col { display: grid; grid-template-columns: 1.4fr 1fr; gap: 12px; }
.three-col { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.progress { height: 9px; background: var(--bg); border: 1px solid var(--border); border-radius: 999px; overflow: hidden; margin-top: 6px; }
.progress > div { height: 100%; }
.obj-row { border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px; margin-bottom: 10px; background: var(--surface); }
.emp-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.emp { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 14px; }
.emp .ename { font-weight: 650; font-size: 14px; }
.emp .erole { color: var(--muted); font-size: 12.5px; margin-top: 2px; }
.emp .email { color: var(--muted); font-size: 12.5px; margin-top: 6px; word-break: break-all; }
.calendar { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; }
.calendar .dow { font-size: 10.5px; text-transform: uppercase; color: var(--muted); font-weight: 700; text-align: center; padding: 4px 0; }
.calendar .day { min-height: 92px; border: 1px solid var(--border); border-radius: 10px; padding: 6px; background: var(--surface); font-size: 11.5px; }
.calendar .day.off { background: transparent; border-color: transparent; }
.calendar .day.today { border-color: var(--ink); box-shadow: 0 0 0 1px var(--ink); }
.calendar .day .num { font-weight: 700; font-size: 12px; }
.task-chip { display: block; margin-top: 4px; padding: 2px 6px; border-radius: 6px; font-size: 10.5px; background: var(--bg); border: 1px solid var(--border); color: var(--ink); text-decoration: none; }
.task-chip.done { color: var(--green); }
.task-chip.late { color: var(--red); border-color: #f0c9c4; }
.steps li { margin-bottom: 10px; font-size: 14.5px; line-height: 1.5; }
.steps code { background: var(--bg); padding: 2px 6px; border-radius: 6px; font-size: 12.5px; }
.reco { border: 1px solid var(--border); border-left: 4px solid var(--accent); border-radius: 10px; background: var(--surface); padding: 9px 12px; font-size: 13px; margin-bottom: 8px; }
a.reco { display: block; color: inherit; text-decoration: none; }
a.reco:hover { border-left-color: var(--ink); background: var(--bg); }
a.reco::after { content: " →"; color: var(--muted); }
.chat-box { height: 340px; overflow-y: auto; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); padding: 12px; }
.chat-msg { margin: 6px 0; padding: 9px 13px; border-radius: 12px; max-width: 82%; font-size: 13.5px; white-space: pre-wrap; }
.chat-msg.user { background: var(--ink); color: #fff; margin-left: auto; }
.chat-msg.bot { background: var(--bg); border: 1px solid var(--border); }
.chat-input { display: flex; gap: 8px; margin-top: 10px; }
.chat-input input { flex: 1; border-radius: 999px; }
.ocr-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; align-items: start; }
.ocr-preview { border: 1px solid var(--border); border-radius: 12px; background: var(--surface); padding: 8px; }
.ocr-preview iframe, .ocr-preview img { width: 100%; border: 0; min-height: 420px; }
.src-badge { font-size: 12px; color: var(--muted); margin-bottom: 6px; display: block; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.form-grid .full { grid-column: 1 / -1; }
label { font-size: 12.5px; font-weight: 600; color: var(--muted); }
input, select, textarea { border-radius: 10px !important; }
details.form { border: 1px dashed var(--border); border-radius: 12px; padding: 10px 14px; margin-top: 12px; background: #fbfaf7; }
details.form summary { cursor: pointer; font-weight: 650; font-size: 13.5px; }
details.form form { margin-top: 10px; }
.footer { border-top: 1px solid var(--border); margin-top: 44px; padding: 22px 0 36px; color: var(--muted); font-size: 12.5px; }
.login-wrap { min-height: calc(100vh - 120px); display: flex; align-items: center; }
.login-grid { display: grid; grid-template-columns: 1.1fr 1fr; gap: 44px; align-items: center; width: 100%; padding: 44px 0; }
.login-hero h1 { font-size: 38px; }
.ticks { list-style: none; padding: 0; margin: 20px 0 0; display: flex; flex-direction: column; gap: 9px; color: var(--muted); font-size: 14.5px; }
.ticks li::before { content: "✓"; color: var(--green); font-weight: 800; margin-right: 10px; }
.login-card { background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 30px; box-shadow: 0 20px 50px rgba(20,23,28,.06); }
.login-card form { display: flex; flex-direction: column; gap: 12px; }
@media (max-width: 940px) {
  .stats { grid-template-columns: repeat(2, 1fr); }
  .companies, .emp-grid, .three-col { grid-template-columns: repeat(2, 1fr); }
  .two-col, .ocr-grid, .form-grid { grid-template-columns: 1fr; }
  .login-grid { grid-template-columns: 1fr; gap: 22px; }
  h1 { font-size: 30px; }
  .nav-links { display: none; }
  .calendar .day { min-height: 64px; }
}
.compta-nav { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 14px; }
.compta-nav a { font-size: 12.5px; font-weight: 600; color: var(--muted); text-decoration: none; border: 1px solid var(--border); border-radius: 999px; padding: 5px 12px; background: var(--surface); }
.compta-nav a.on { color: #fff; background: var(--ink); border-color: var(--ink); }
.solde-neg { color: var(--red); font-weight: 700; }
.solde-pos { color: var(--green); font-weight: 700; }
.ok { color: var(--green); font-weight: 700; }
.ko { color: var(--red); font-weight: 700; }
.import-row td { font-size: 12.5px; }
"""


def status_badge(status):
    cls = {"À faire": "todo", "En cours": "doing", "Terminé": "done"}.get(status, "todo")
    return '<span class="badge ' + cls + '">' + esc(status) + "</span>"


def invoice_badge(statut):
    cls = {"payée": "st-payee", "impayée": "st-impayee", "à venir": "st-a-venir", "émise": "st-emise", "brouillon": "st-brouillon"}.get(statut, "st-brouillon")
    return '<span class="badge ' + cls + '">' + esc(statut) + "</span>"


def nav_html(user):
    if not user:
        return ""
    links = []
    if user["role"] == "admin":
        links.append('<a href="/portail">🏢 Portail</a>')
        links.append('<a href="/">Tableau de bord</a>')
        links.append('<a href="/compta">Comptabilité</a>')
        links.append('<a href="/calendrier">Calendrier</a>')
        links.append('<a href="/documents">Documents</a>')
        links.append('<a href="/chat">Assistant IA</a>')
    else:
        cid = user.get("company_id")
        if cid:
            links.append('<a href="/societe?id=%d">Ma société</a>' % cid)
            links.append('<a href="/compta?societe=%d">Comptabilité</a>' % cid)
        links.append('<a href="/calendrier">Calendrier</a>')
        links.append('<a href="/documents">Documents</a>')
        links.append('<a href="/chat">Assistant IA</a>')
    add = ""
    if user["role"] == "admin":
        add = '<a class="btn btn-primary btn-small" href="/compte/nouveau">+ Employé</a>'
    return (
        '<nav class="nav"><div class="wrap nav-in">'
        '<a class="logo" href="/"><span class="logo-mark">AZ</span>AZER Portail</a>'
        '<div class="nav-links">' + "".join(links) + "</div>"
        '<div class="nav-right">' + nav_switch_html(user) + '<form class="nav-search" action="/recherche" method="get"><input type="search" name="q" placeholder="Rechercher… (n°, tâche, doc, société)" autocomplete="off" required></form><span class="user">' + esc(user["username"]) + " (" + esc(user["role"]) + ")</span>" + add
        + '<a class="btn btn-small" href="/logout">Se déconnecter</a></div>'
        "</div></nav>"
    )


def nav_switch_html(user):
    if not user or user.get("role") != "admin":
        return ""
    try:
        from db import get_db

        db = get_db()
        comps = db.execute("SELECT id, name FROM companies ORDER BY is_mother DESC, name").fetchall()
        db.close()
    except Exception:
        return ""
    if not comps:
        return ""
    opts = '<option value="">Changer de société…</option>' + "".join('<option value="%d">%s</option>' % (c["id"], esc(c["name"])) for c in comps)
    return ('<select class="nav-switch" title="Aller directement à une société" '
            'onchange="if(this.value)location.href=\'/societe?id=\'+this.value">' + opts + "</select>")


def page(title, body, user=None):
    nav = nav_html(user)
    footer = '<footer class="footer"><div class="wrap">AZER Portail — société mère AZER ADVISERS · suivi des 14 filiales · prototype interne · template Pico CSS (MIT)</div></footer>'
    return (
        "<!DOCTYPE html>\n<html lang=\"fr\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>" + esc(title) + " - AZER Portail</title>\n"
        '<link rel="stylesheet" href="/static/pico.min.css">\n'
        "<style>" + CSS + "</style>\n</head>\n<body>\n" + nav + "\n" + body + "\n" + footer + "\n</body>\n</html>"
    )


def login_html(error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    body = (
        '<main class="wrap login-wrap"><div class="login-grid">'
        '<div class="login-hero">'
        '<span class="eyebrow">AZER ADVISERS — Portail Groupe</span>'
        "<h1>Le pilotage de toutes vos filiales, en un seul endroit.</h1>"
        '<p class="sub">Visibilité générale : avancement, bénéfice et rentabilité de chaque société, objectifs, tâches, factures et documents.</p>'
        '<ul class="ticks">'
        "<li>Tableau de bord consolidé avec graphiques</li>"
        "<li>Page détaillée par filiale (14 sociétés)</li>"
        "<li>Calendrier des tâches, recommandations, assistant IA</li>"
        "<li>Import de factures avec lecture OCR</li>"
        "<li>Espace documentaire groupe &amp; par société</li>"
        "</ul>"
        "</div>"
        '<div class="login-card">' + err
        + '<form method="post" action="/login"><h2>Connexion</h2>'
        '<label>Nom d\'utilisateur<input type="text" name="username" required autofocus></label>'
        '<label>Mot de passe<input type="password" name="password" required></label>'
        '<button class="btn btn-primary" type="submit" style="width:100%">Se connecter</button>'
        "</form></div></div></main>"
    )
    return page("Connexion", body)


def alerts_html(alerts):
    if not alerts:
        return ""
    rows = "".join(('<a class="alert" href="' + esc(a["href"]) + '">' + esc(a["text"]) + "</a>") if isinstance(a, dict) else ('<div class="alert">' + esc(a) + "</div>") for a in alerts)
    return '<article class="panel"><div class="panel-head"><h2>⚠️ Alertes</h2></div>' + rows + "</article>"


def recos_html(recos):
    return "".join('<a class="reco" href="' + esc(r["href"]) + '">' + esc(r["icon"] + " " + r["text"]) + "</a>" for r in recos) if recos else '<p class="muted">Aucune recommandation.</p>'


def recos_panel_html(recos):
    return '<article class="panel"><div class="panel-head"><h2>🎯 Recommandations du moment (cliquez pour ouvrir la source)</h2><a class="btn btn-small" href="/calendrier">Calendrier</a></div>' + recos_html(recos) + "</article>"


def dashboard_html(user, totals, rows, chart_benef, chart_donut, chart_line, alerts, societe_form, kpi_form, recos=()):
    cards = (
        '<div class="stats">'
        '<a class="stat" href="/compta/detail-ca?societe=groupe"><div class="num">' + fmt_mad(totals["ca"]) + '</div><div class="lbl">CA du mois (filiales) — voir le détail</div></a>'
        '<a class="stat" href="/compta/cpc?societe=groupe"><div class="num">' + fmt_mad(totals["benefice"]) + '</div><div class="lbl">Bénéfice du mois — voir le CPC</div></a>'
        '<a class="stat" href="/compta/cpc?societe=groupe"><div class="num">' + ("%.0f%%" % totals["marge"]) + '</div><div class="lbl">Marge — voir le CPC</div></a>'
        '<a class="stat" href="/calendrier"><div class="num">' + str(totals["tasks_done"]) + "/" + str(totals["tasks_total"]) + '</div><div class="lbl">Tâches terminées — voir le calendrier</div></a>'
        '<a class="stat" href="/compta/balance-agee"><div class="num">' + fmt_mad(totals["creances"]) + '</div><div class="lbl">Factures émises impayées — balance âgée</div></a>'
        "</div>"
    )
    table_rows = []
    for r in rows:
        pct = r["obj_pct"]
        table_rows.append(
            "<tr>"
            '<td>' + ('<img src="/societe/logo?id=' + str(r["id"]) + '" style="max-height:26px;vertical-align:middle;margin-right:6px;border-radius:6px">' if r.get("logo") else "") + '<a href="/societe?id=' + str(r["id"]) + '"><strong>' + esc(r["name"]) + "</strong></a><br><span class=\"muted\">" + esc(r["secteur"]) + " · " + esc(r["ville"]) + "</span></td>"
            '<td><a href="/compta/detail-ca?societe=' + str(r["id"]) + '">' + fmt_mad(r["ca"]) + "</a></td>"
            '<td><a href="/compta/detail-depenses?societe=' + str(r["id"]) + '">' + fmt_mad(r["dep"]) + "</a></td>"
            '<td><strong><a href="/compta/cpc?societe=' + str(r["id"]) + '">' + fmt_mad(r["benef"]) + "</a></strong></td>"
            '<td><a href="/compta/cpc?societe=' + str(r["id"]) + '">' + ("%.0f%%" % r["marge"]) + "</a></td>"
            "<td>" + fmt_mad(r["objectif_ca"]) + "</td>"
            '<td>' + ("%.0f%%" % pct) + '<div class="progress"><div style="width:' + str(min(100, int(pct))) + '%"></div></div></td>'
            '<td><a href="/societe?id=' + str(r["id"]) + '#taches">' + str(r["td"]) + "/" + str(r["tt"]) + "</a></td>"
            "</tr>"
        )
    body = (
        '<main class="wrap">'
        '<section class="hero">'
        '<span class="eyebrow">Tableau de bord — AZER ADVISERS</span>'
        "<h1>La performance de vos 14 filiales,<br>vue d'ensemble.</h1>"
        '<p class="sub">Chiffre d\'affaires, dépenses, bénéfice et rentabilité par société, objectifs vs réalisé, tâches accomplies — en MAD, mois en cours.</p>'
        '<div class="hero-actions">'
        '<a class="btn btn-primary" href="#societes">Voir les sociétés</a>'
        '<a class="btn" href="/calendrier">Calendrier des tâches</a>'
        '<a class="btn" href="/documents">Documents</a>'
        '<a class="btn" href="/chat">Assistant IA</a>'
        "</div></section>"
        + alerts_html(alerts)
        + (recos_panel_html(recos) if recos else "")
        + cards
        + '<div class="two-col">'
        + '<div class="chart-card"><h3>Bénéfice du mois par société (MAD)</h3>' + chart_benef + "</div>"
        + '<div class="chart-card"><h3>Répartition des tâches</h3><div style="display:flex;justify-content:center">' + chart_donut + "</div></div>"
        + "</div>"
        + '<div class="chart-card" style="margin-top:12px"><h3>CA du groupe — 3 derniers mois (MAD)</h3>' + chart_line + "</div>"
        + '<article class="panel" id="societes"><div class="panel-head"><h2>Vos sociétés</h2></div>'
        + "<table><thead><tr><th>Société</th><th>CA mois</th><th>Dépenses</th><th>Bénéfice</th><th>Marge</th><th>Obj. CA</th><th>Atteint</th><th>Tâches</th></tr></thead><tbody>"
        + "".join(table_rows) + "</tbody></table></article>"
        + societe_form + kpi_form
        + "</main>"
    )
    return page("Tableau de bord", body, user)


def societe_form_html(companies=None, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    return (
        '<details class="form"><summary>+ Ajouter une filiale (admin)</summary>'
        '<form method="post" action="/societe/nouvelle"><div class="form-grid">'
        '<label class="full">Nom<input name="name" required></label>'
        '<label>Secteur<input name="secteur"></label>'
        '<label>Ville<input name="ville"></label>'
        '<label>ICE<input name="ice"></label>'
        '<label>Objectif CA mensuel (MAD)<input name="objectif_ca" type="number" step="0.01" value="500000"></label>'
        "</div>" + err + '<button class="btn btn-primary" type="submit" style="margin-top:10px">Créer la société</button></form></details>'
    )


def kpi_form_html(companies, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    options = "".join('<option value="%d">%s</option>' % (c["id"], esc(c["name"])) for c in companies)
    return (
        '<details class="form"><summary>+ Saisir les KPI du mois (admin)</summary>'
        '<form method="post" action="/kpi/nouvelle"><div class="form-grid">'
        '<label>Société<select name="societe">' + options + "</select></label>"
        '<label>Mois (AAAA-MM)<input name="month" placeholder="2026-01" required></label>'
        '<label>CA (MAD)<input name="ca" type="number" step="0.01" required></label>'
        '<label>Dépenses (MAD)<input name="depenses" type="number" step="0.01" required></label>'
        '<label>Tâches totales<input name="tasks_total" type="number" value="0"></label>'
        '<label>Tâches terminées<input name="tasks_done" type="number" value="0"></label>'
        "</div>" + err + '<button class="btn btn-primary" type="submit" style="margin-top:10px">Enregistrer</button></form></details>'
    )


def company_html(user, c, kpis, chart_line, employees, clients, tasks, objectives, invoices, docs, can_edit, missions=(), juridique=(), gantt="", plan_mois="", plan_prev="", plan_next=""):
    chips = (
        '<div class="chips"><span class="chip">' + esc(c["secteur"]) + "</span>"
        '<span class="chip">' + esc(c["ville"]) + "</span>"
        + ('<span class="chip">ICE ' + esc(c["ice"]) + "</span>" if c["ice"] else "")
        + '<span class="chip">Objectif CA : ' + fmt_mad(c["objectif_ca"]) + "</span>"
        + '<span class="chip">' + str(len(employees)) + " employés</span>"
        + '<span class="chip">' + str(len(clients)) + " clients</span></div>"
    )
    tabs = ('<div class="tabs">'
            '<a href="#fiche">Accueil</a><a href="#missions">Missions &amp; planning</a><a href="#taches">Tâches</a>'
            '<a href="#factures">Factures</a><a href="#juridique">Juridique &amp; documents</a><a href="#employes">Employés &amp; clients</a></div>')
    obj_html = []
    for o in objectives:
        obj_html.append(
            '<div class="obj-row"><strong>' + esc(o["label"]) + "</strong> "
            '<span class="muted">cible ' + fmt_mad(o["target"]) + " · échéance " + esc(o["deadline"] or "—") + "</span>"
            '<div style="display:flex;justify-content:space-between"><span class="muted">' + str(o["done"]) + "/" + str(o["total"]) + " tâches</span><strong>" + str(o["pct"]) + "%</strong></div>"
            + "</div>"
        )
    if not obj_html:
        obj_html = ['<p class="muted">Aucun objectif.</p>']
    task_rows = []
    for t in tasks:
        task_rows.append(
            "<tr><td><strong>" + esc(t["title"]) + "</strong>" + ('<br><span class="muted">' + esc(t["description"]) + "</span>" if t["description"] else "") + "</td>"
            "<td>" + esc(t["employee_name"]) + "</td><td>" + status_badge(t["status"]) + "</td>"
            '<td>' + esc(t["due_date"] or "—") + "</td>"
            '<td>' + esc(t["obj_label"] or "—") + "</td><td>" + esc(t["mission_label"] if "mission_label" in t.keys() and t["mission_label"] else "—") + "</td><td>" + esc(t["updated_at"]) + "</td></tr>"
        )
    emp_html = "".join(
        '<div class="emp"><div class="ename">' + esc(e["name"]) + "</div><div class=\"erole\">" + esc(e["role"]) + "</div>"
        '<div class="email">' + esc(e["email"]) + "</div>"
        + ('<span class="chip">compte : ' + esc(e["username"]) + "</span>" if e["username"] else '<span class="chip">pas de compte</span>')
        + "</div>"
        for e in employees
    ) or '<p class="muted">Aucun employé.</p>'
    cli_rows = "".join(
        "<tr><td><strong>" + esc(cl["name"]) + "</strong></td><td>" + esc(cl["contact"]) + "</td><td>" + esc(cl["email"]) + "</td><td>" + esc(cl["phone"]) + "</td></tr>"
        for cl in clients
    ) or '<tr><td colspan="4" class="muted">Aucun client.</td></tr>'
    inv_rows = []
    for i in invoices:
        src = ' <a class="btn btn-small" href="/document?id=' + str(i["document_id"]) + '">source</a>' if i["document_id"] else ""
        num = ('<a href="/document?id=' + str(i["document_id"]) + '"><strong>' + esc(i["numero"]) + "</strong></a>") if i["document_id"] else ("<strong>" + esc(i["numero"]) + "</strong>")
        inv_rows.append(
            "<tr><td>" + invoice_badge(i["statut"]) + "</td><td>" + esc(i["type"]) + "</td><td>" + num + "</td>"
            "<td>" + esc(i["fournisseur"]) + "</td><td>" + esc(i["prestation"]) + src + "</td>"
            "<td>" + esc(i["date"]) + "</td><td>" + esc(i["echeance"] or "—") + "</td>"
            "<td>" + fmt_mad(i["ht"]) + "</td><td>" + fmt_mad(i["tva"]) + "</td><td><strong>" + fmt_mad(i["ttc"]) + "</strong></td></tr>"
        )
    doc_rows = "".join(
        "<tr><td><strong>" + esc(d["name"]) + "</strong></td><td>" + fmt_size(d["size"]) + "</td><td>" + esc(d["uploaded_by"]) + "</td><td>" + esc(d["uploaded_at"]) + "</td>"
        '<td><a class="btn btn-small" href="/document?id=' + str(d["id"]) + '">Télécharger</a></td></tr>'
        for d in docs
    ) or '<tr><td colspan="5" class="muted">Aucun document.</td></tr>'
    forms = ""
    if can_edit:
        emp_opts = "".join('<option value="%d">%s</option>' % (e["id"], esc(e["name"])) for e in employees)
        obj_opts = '<option value="">—</option>' + "".join('<option value="%d">%s</option>' % (o["id"], esc(o["label"])) for o in objectives)
        mis_opts = '<option value="">— aucune mission —</option>' + "".join('<option value="%d">%s</option>' % (m["id"], esc(m["title"])) for m in missions)
        st_opts = "".join('<option>%s</option>' % s for s in STATUTS_TACHES)
        inv_st = "".join('<option>%s</option>' % s for s in STATUTS_FACTURES)
        forms = (
            '<details class="form"><summary>+ Ajouter une tâche</summary><form method="post" action="/tache/nouvelle" class="form-grid">'
            '<input type="hidden" name="societe" value="' + str(c["id"]) + '">'
            '<label class="full">Titre<input name="title" required></label>'
            '<label class="full">Description<textarea name="description" rows="2"></textarea></label>'
            '<label>Employé<select name="employe">' + emp_opts + "</select></label>"
            '<label>Objectif<select name="objectif">' + obj_opts + "</select></label>"
            '<label>Mission<select name="mission">' + mis_opts + "</select></label>"
            '<label>Statut<select name="statut">' + st_opts + "</select></label>"
            '<label>Échéance<input name="due_date" type="date"></label>'
            '<button class="btn btn-primary" type="submit">Ajouter</button></form></details>'
            '<details class="form"><summary>+ Ajouter un objectif</summary><form method="post" action="/objectif/nouveau" class="form-grid">'
            '<input type="hidden" name="societe" value="' + str(c["id"]) + '">'
            '<label class="full">Libellé<input name="label" required></label>'
            '<label>Cible (MAD)<input name="target" type="number" step="0.01" required></label>'
            '<label>Échéance<input name="deadline" type="date"></label>'
            '<button class="btn btn-primary" type="submit">Ajouter</button></form></details>'
            '<details class="form"><summary>+ Ajouter un client</summary><form method="post" action="/client/nouveau" class="form-grid">'
            '<input type="hidden" name="societe" value="' + str(c["id"]) + '">'
            '<label>Nom<input name="name" required></label><label>Contact<input name="contact"></label>'
            '<label>Email<input name="email" type="email"></label><label>Téléphone<input name="phone"></label>'
            '<button class="btn btn-primary" type="submit">Ajouter</button></form></details>'
            '<details class="form"><summary>+ Ajouter une facture manuellement</summary><form method="post" action="/facture/enregistrer" class="form-grid">'
            '<input type="hidden" name="societe" value="' + str(c["id"]) + '">'
            '<label>Type<select name="type"><option value="recue">reçue (fournisseur)</option><option value="emise">émise (AZER → filiale)</option></select></label>'
            '<label>Numéro<input name="numero"></label>'
            '<label>Fournisseur / Client<input name="fournisseur"></label>'
            '<label>Prestation / motif<input name="prestation"></label>'
            '<label>Date<input name="date" type="date"></label>'
            '<label>Échéance<input name="echeance" type="date"></label>'
            '<label>HT (MAD)<input name="ht" type="number" step="0.01"></label>'
            '<label>TVA (MAD)<input name="tva" type="number" step="0.01"></label>'
            '<label>TTC (MAD)<input name="ttc" type="number" step="0.01"></label>'
            '<label>Statut<select name="statut">' + inv_st + "</select></label>"
            '<button class="btn btn-primary" type="submit">Enregistrer</button></form></details>'
            '<details class="form"><summary>📄 Importer une facture (lecture OCR automatique)</summary>'
            '<form method="post" action="/facture/import" enctype="multipart/form-data">'
            '<input type="hidden" name="societe" value="' + str(c["id"]) + '">'
            '<label class="full">Fichier facture (PDF, image, txt)<input type="file" name="file" required></label>'
            '<label>Type<select name="type"><option value="recue">reçue (fournisseur)</option><option value="emise">émise</option></select></label>'
            '<button class="btn btn-primary" type="submit">Importer &amp; lire (OCR)</button>'
            '<p class="muted">Les champs sont extraits automatiquement ; la source reste visible pour vérification.</p></form></details>'
            '<details class="form"><summary>+ Ajouter une mission</summary><form method="post" action="/mission/nouvelle" class="form-grid">'
            '<input type="hidden" name="societe" value="' + str(c["id"]) + '">'
            '<label class="full">Titre de la mission<input name="title" required></label>'
            '<label class="full">Description<textarea name="description" rows="2"></textarea></label>'
            '<label>Client<select name="client"><option value="">—</option>' + "".join('<option value="%d">%s</option>' % (cl["id"], esc(cl["name"])) for cl in clients) + "</select></label>"
            '<label>Date de début<input name="date_debut" type="date"></label>'
            '<label>Date de fin prévue<input name="date_fin" type="date"></label>'
            '<label>Budget (MAD)<input name="budget" type="number" step="0.01" value="0"></label>'
            '<label>Statut<select name="statut">' + "".join("<option>%s</option>" % s for s in STATUTS_MISSIONS) + "</select></label>"
            '<button class="btn btn-primary" type="submit">Ajouter la mission</button></form></details>'
        )
    fiche_rows = []
    for key, label, _typ in FICHE_FIELDS:
        v = c[key]
        if v is None or v == "":
            continue
        if key in ("capital", "objectif_ca"):
            v = fmt_mad(v)
        fiche_rows.append('<tr><td class="muted" style="width:34%">' + label + '</td><td><strong>' + esc(str(v)) + "</strong></td></tr>")
    fiche_html = (
        '<article class="panel" id="fiche"><div class="panel-head"><h2>Fiche société (identité légale, fiscale, bancaire, contact)</h2></div>'
        "<table><tbody>" + ("".join(fiche_rows) or '<tr><td class="muted">Fiche vide — complétez-la via « ✏️ Modifier la fiche ».</td></tr>') + "</tbody></table></article>"
    )
    mis_rows = []
    for m in missions:
        st_opts = "".join('<option value="%s"%s>%s</option>' % (s, ' selected' if m["statut"] == s else "", s) for s in STATUTS_MISSIONS)
        if can_edit:
            statut_cell = ('<form method="post" action="/mission/statut" style="display:flex;gap:4px;align-items:center"><input type="hidden" name="id" value="' + str(m["id"]) + '"><input type="hidden" name="societe" value="' + str(c["id"]) + '"><select name="statut">' + st_opts + '</select><button class="btn btn-small" type="submit">OK</button></form>')
            del_cell = ('<form method="post" action="/mission/supprimer" style="display:inline"><input type="hidden" name="id" value="' + str(m["id"]) + '"><input type="hidden" name="societe" value="' + str(c["id"]) + '"><button class="btn btn-small" type="submit">Supprimer</button></form>')
        else:
            statut_cell = status_badge(m["statut"])
            del_cell = ""
        mis_rows.append(
            "<tr><td><strong>" + esc(m["title"]) + "</strong><br><span class=\"muted\">" + esc(m["description"]) + "</span></td>"
            "<td>" + esc(m["client_name"] or "—") + "</td>"
            "<td>" + esc(m["date_debut"] or "—") + "</td><td>" + esc(m["date_fin"] or "—") + "</td>"
            "<td>" + fmt_mad(m["budget"]) + "</td>"
            "<td>" + statut_cell + "</td>"
            '<td>' + str(m["done"]) + "/" + str(m["total"]) + ' <div class="progress"><div style="width:' + str(m["pct"]) + '%"></div></div></td>'
            "<td>" + del_cell + "</td></tr>"
        )
    missions_html = (
        '<article class="panel" id="missions"><div class="panel-head"><h2>Missions (projets en cours)</h2><a class="btn btn-small" href="#planning">Voir le planning</a></div>'
        "<table><thead><tr><th>Mission</th><th>Client</th><th>Début</th><th>Fin</th><th>Budget</th><th>Statut</th><th>Avancement</th><th></th></tr></thead><tbody>"
        + ("".join(mis_rows) or '<tr><td colspan="8" class="muted">Aucune mission — ajoutez-en une ci-dessous.</td></tr>') + "</tbody></table></article>"
    )
    planning_html = (
        '<article class="panel" id="planning"><div class="panel-head"><h2>Planning — ' + esc(month_label(plan_mois)) + '</h2>'
        '<div style="display:flex;gap:8px">'
        + '<a class="btn btn-small" href="/societe?id=' + str(c["id"]) + "&mois=" + esc(plan_prev) + '#planning">‹ ' + esc(month_label(plan_prev)) + "</a>"
        + '<a class="btn btn-small" href="/societe?id=' + str(c["id"]) + "&mois=" + esc(plan_next) + '#planning">' + esc(month_label(plan_next)) + " ›</a></div></div>"
        + gantt
        + '<p class="muted">Barres = missions (couleur selon le statut, remplissage = avancement des tâches) · losanges = tâches à leur échéance (vert = terminée, bleu = en cours, ambre = à faire) · ligne rouge pointillée = aujourd\'hui.</p></article>'
    )
    jur_rows = []
    for d in juridique:
        cat = esc(d["categorie"].replace("juridique — ", "")) if d["categorie"] else ""
        del_btn = (' <form method="post" action="/document/supprimer" style="display:inline"><input type="hidden" name="id" value="' + str(d["id"]) + '"><input type="hidden" name="retour" value="/societe?id=' + str(c["id"]) + '#juridique"><button class="btn btn-small" type="submit">Supprimer</button></form>') if can_edit else ""
        jur_rows.append("<tr><td><strong>" + esc(d["name"]) + "</strong></td><td><span class=\"chip\">" + cat + "</span></td><td>" + fmt_size(d["size"]) + "</td><td>" + esc(d["uploaded_by"]) + "</td><td>" + esc(d["uploaded_at"]) + '</td><td><a class="btn btn-small" href="/document?id=' + str(d["id"]) + '">Télécharger</a>' + del_btn + "</td></tr>")
    cat_opts = "".join("<option>" + esc(x) + "</option>" for x in CATEGORIES_JURIDIQUES)
    jur_upload = ('<details class="form"><summary>📁 Ajouter un document juridique</summary><form method="post" action="/juridique/upload" enctype="multipart/form-data">'
        '<input type="hidden" name="societe" value="' + str(c["id"]) + '">'
        '<label class="full">Fichier (PDF, image, Office, txt…)<input type="file" name="file" required></label>'
        '<label>Catégorie<select name="categorie">' + cat_opts + "</select></label>"
        '<label>Nom affiché<input name="name"></label>'
        '<button class="btn btn-primary" type="submit">Ajouter au dossier juridique</button></form></details>') if can_edit else ""
    juridique_html = (
        '<article class="panel" id="juridique"><div class="panel-head"><h2>Dossier juridique</h2><a class="btn btn-small" href="/documents?societe=' + str(c["id"]) + '">Tous les documents</a></div>'
        "<table><thead><tr><th>Document</th><th>Catégorie</th><th>Taille</th><th>Par</th><th>Date</th><th></th></tr></thead><tbody>"
        + ("".join(jur_rows) or '<tr><td colspan="6" class="muted">Aucun document juridique pour l\'instant.</td></tr>') + "</tbody></table>" + jur_upload + "</article>"
    )
    body = (
        '<main class="wrap">'
        '<section class="hero" style="padding:40px 0 8px">'
        '<div><a class="btn btn-small" href="/">← Tableau de bord</a>' + (' <a class="btn btn-small" href="/portail">🏢 Changer de société</a>' if user["role"] == "admin" else "")
        + (' <a class="btn btn-small" href="/societe/editer?id=' + str(c["id"]) + '">✏️ Modifier la fiche</a>' if user["role"] == "admin" else "")
        + ' <button class="btn btn-small" onclick="window.print()">🖨️ Imprimer / PDF</button></div>'
        + ('<div><img src="/societe/logo?id=' + str(c["id"]) + '" alt="logo ' + esc(c["name"]) + '" style="max-height:64px;border-radius:12px;margin-top:10px"></div>' if c["logo"] else "")
        + '<span class="eyebrow">' + ("Société mère" if c["is_mother"] else "Filiale") + "</span>"
        "<h1>" + esc(c["name"]) + "</h1>" + chips + tabs + "</section>"
        + fiche_html
        + '<article class="panel" id="apercu"><div class="panel-head"><h2>Vue d\'ensemble — CA sur 3 mois (MAD)</h2></div>' + chart_line + "</article>"
        + missions_html + planning_html + juridique_html
        + '<article class="panel" id="objectifs"><div class="panel-head"><h2>Objectifs &amp; avancement</h2></div>' + "".join(obj_html) + "</article>"
        '<article class="panel" id="taches"><div class="panel-head"><h2>Tâches</h2><a class="btn btn-small" href="/calendrier">Calendrier</a></div>'
        "<table><thead><tr><th>Tâche</th><th>Employé</th><th>Statut</th><th>Échéance</th><th>Objectif</th><th>Mission</th><th>MàJ</th></tr></thead><tbody>"
        + ("".join(task_rows) or '<tr><td colspan="7" class="muted">Aucune tâche.</td></tr>') + "</tbody></table></article>"
        '<article class="panel" id="employes"><div class="panel-head"><h2>Employés</h2></div><div class="emp-grid">' + emp_html + "</div></article>"
        '<article class="panel" id="clients"><div class="panel-head"><h2>Clients</h2></div>'
        "<table><thead><tr><th>Client</th><th>Contact</th><th>Email</th><th>Téléphone</th></tr></thead><tbody>" + cli_rows + "</tbody></table></article>"
        '<article class="panel" id="factures"><div class="panel-head"><h2>Factures (reçues &amp; émises par AZER)</h2></div>'
        "<table><thead><tr><th>Statut</th><th>Type</th><th>N°</th><th>Fournisseur/Client</th><th>Prestation</th><th>Date</th><th>Échéance</th><th>HT</th><th>TVA</th><th>TTC</th></tr></thead><tbody>"
        + ("".join(inv_rows) or '<tr><td colspan="10" class="muted">Aucune facture.</td></tr>') + "</tbody></table></article>"
        '<article class="panel" id="documents"><div class="panel-head"><h2>Documents</h2><a class="btn btn-small" href="/documents">Espace documentaire</a></div>'
        "<table><thead><tr><th>Nom</th><th>Taille</th><th>Par</th><th>Date</th><th></th></tr></thead><tbody>" + doc_rows + "</tbody></table></article>"
        + (forms if can_edit else "")
        + "</main>"
    )
    return page(c["name"], body, user)


def calendar_html(user, year, month, days, recos, prev_m, next_m):
    today = days["today"]
    cells = []
    for name in ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]:
        cells.append('<div class="dow">' + name + "</div>")
    for day in days["cells"]:
        if day is None:
            cells.append('<div class="day off"></div>')
            continue
        dstr = day["date"]
        cls = "day today" if dstr == today else "day"
        chips = ""
        for t in day["tasks"]:
            chip_cls = "task-chip done" if t["status"] == "Terminé" else ("task-chip late" if t["due_date"] < today else "task-chip")
            chips += '<a class="' + chip_cls + '" href="/societe?id=' + str(t["company_id"]) + '#taches" title="' + esc(t["employee_name"]) + '">' + esc(t["title"]) + "</a>"
        cells.append('<div class="' + cls + '"><div class="num">' + str(day["num"]) + "</div>" + chips + "</div>")
    reco_html = recos_html(recos)
    h1 = "<h1>Tâches du mois — %02d/%d</h1>" % (month, year)
    body = (
        '<main class="wrap">'
        '<section class="hero" style="padding:40px 0 16px">'
        '<span class="eyebrow">Calendrier</span>'
        + h1 +
        '<div class="hero-actions">'
        '<a class="btn" href="/calendrier?mois=' + prev_m + '">← Mois précédent</a>'
        '<a class="btn" href="/calendrier?mois=' + next_m + '">Mois suivant →</a>'
        "</div></section>"
        '<div class="two-col">'
        '<article class="panel"><div class="calendar">' + "".join(cells) + "</div></article>"
        '<article class="panel"><div class="panel-head"><h2>Recommandations</h2></div>' + reco_html + "</article>"
        "</div></main>"
    )
    return page("Calendrier", body, user)


def documents_html(user, docs, companies, q, societe, can_upload, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    opts = ['<option value="">Groupe (toutes les sociétés)</option>'] + ['<option value="%d"%s>%s</option>' % (c["id"], " selected" if str(c["id"]) == str(societe) else "", esc(c["name"])) for c in companies]
    rows = []
    for d in docs:
        scope = '<a href="/societe?id=' + str(d["company_id"]) + '">' + esc(d["company_name"]) + "</a>" if d["company_id"] else "Groupe"
        del_btn = ' <form method="post" action="/document/supprimer" style="display:inline"><input type="hidden" name="id" value="' + str(d["id"]) + '"><button class="btn btn-small" type="submit">Supprimer</button></form>' if user["role"] == "admin" else ""
        rows.append(
            "<tr><td><strong>" + esc(d["name"]) + "</strong></td><td>" + scope + "</td><td>" + fmt_size(d["size"]) + "</td><td>" + esc(d["uploaded_by"]) + "</td><td>" + esc(d["uploaded_at"]) + "</td>"
            '<td><a class="btn btn-small" href="/document?id=' + str(d["id"]) + '">Télécharger</a>' + del_btn + "</td></tr>"
        )
    upload = ""
    if can_upload:
        upload = (
            '<details class="form"><summary>📤 Ajouter un document</summary>'
            '<form method="post" action="/documents/upload" enctype="multipart/form-data"><div class="form-grid">'
            '<label class="full">Fichier<input type="file" name="file" required></label>'
            '<label>Espace<select name="societe">' + "".join(opts) + "</select></label>"
            '<label>Nom affiché (optionnel)<input name="name"></label>'
            "</div>" + err + '<button class="btn btn-primary" type="submit" style="margin-top:10px">Envoyer</button>'
            '<p class="muted">PDF, images, txt, csv, Word, Excel, zip — max 10 Mo.</p></form></details>'
        )
    body = (
        '<main class="wrap">'
        '<section class="hero" style="padding:40px 0 16px"><span class="eyebrow">Espace documentaire</span>'
        "<h1>Documents du groupe et des filiales</h1>"
        '<form method="get" action="/documents" class="filters" style="display:flex;gap:8px;margin-top:8px">'
        '<input type="search" name="q" value="' + esc(q) + '" placeholder="Rechercher un document…">'
        '<select name="societe">' + "".join(opts) + "</select>"
        '<button class="btn btn-primary" type="submit">Rechercher</button></form></section>'
        '<article class="panel"><table><thead><tr><th>Nom</th><th>Espace</th><th>Taille</th><th>Par</th><th>Date</th><th></th></tr></thead><tbody>'
        + ("".join(rows) or '<tr><td colspan="6" class="muted">Aucun document.</td></tr>')
        + "</tbody></table></article>" + upload + "</main>"
    )
    return page("Documents", body, user)


def ocr_result_html(user, societe, doc, fields, raw_text, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    if doc["mime"] == "application/pdf":
        preview = '<iframe src="/document?id=' + str(doc["id"]) + '"></iframe>'
    elif doc["mime"].startswith("image/"):
        preview = '<img src="/document?id=' + str(doc["id"]) + '" alt="facture">'
    else:
        preview = '<p><a class="btn" href="/document?id=' + str(doc["id"]) + '">Ouvrir la source</a></p>'
    val = lambda k: esc(fields.get(k) or "")
    num = lambda k: ("" if fields.get(k) is None else fields.get(k))
    st_opts = "".join('<option>%s</option>' % s for s in STATUTS_FACTURES)
    body = (
        '<main class="wrap">'
        '<section class="hero" style="padding:40px 0 16px"><span class="eyebrow">Import facture — OCR</span>'
        "<h1>Facture importée : champs extraits automatiquement</h1>"
        '<p class="sub">Vérifiez les champs extraits à droite par rapport à la <strong>source visible à gauche</strong>, corrigez si besoin, puis validez.</p></section>'
        '<div class="ocr-grid">'
        '<article class="panel"><span class="src-badge">📎 Source (vérification) : ' + esc(doc["name"]) + "</span>"
        '<div class="ocr-preview">' + preview + "</div>"
        '<details style="margin-top:10px"><summary>Texte extrait par OCR</summary><pre style="white-space:pre-wrap;font-size:12px">' + esc(raw_text[:4000]) + "</pre></details></article>"
        '<article class="panel"><div class="panel-head"><h2>Champs extraits</h2></div>' + err
        + '<form method="post" action="/facture/enregistrer"><div class="form-grid">'
        '<input type="hidden" name="societe" value="' + str(societe) + '">'
        '<input type="hidden" name="document_id" value="' + str(doc["id"]) + '">'
        '<label>Type<select name="type"><option value="recue"' + (" selected" if True else "") + '>reçue (fournisseur)</option><option value="emise">émise</option></select></label>'
        '<label>Numéro<input name="numero" value="' + val("numero") + '"></label>'
        '<label class="full">Fournisseur / Client<input name="fournisseur" value="' + val("fournisseur") + '"></label>'
        '<label class="full">Prestation / motif<input name="prestation" placeholder="ex : prestation de conseil — mois…"></label>'
        '<label>Date<input name="date" type="date" value="' + val("date") + '"></label>'
        '<label>Échéance<input name="echeance" type="date" value="' + val("echeance") + '"></label>'
        '<label>HT (MAD)<input name="ht" type="number" step="0.01" value="' + str(num("ht")) + '"></label>'
        '<label>TVA (MAD)<input name="tva" type="number" step="0.01" value="' + str(num("tva")) + '"></label>'
        '<label>TTC (MAD)<input name="ttc" type="number" step="0.01" value="' + str(num("ttc")) + '"></label>'
        '<label>Statut<select name="statut">' + st_opts + "</select></label>"
        '<button class="btn btn-primary" type="submit">Valider la facture</button>'
        '<a class="btn" href="/societe?id=' + str(societe) + '#factures">Annuler</a>'
        "</div></form></article></div></main>"
    )
    return page("Import facture OCR", body, user)


def chat_html(user):
    body = (
        '<main class="wrap">'
        '<section class="hero" style="padding:40px 0 16px"><span class="eyebrow">Assistant IA</span>'
        "<h1>Assistant — aide sur les tâches à faire</h1>"
        '<p class="sub">Posez vos questions : tâches du jour, retards, objectifs, factures en attente, recommandations…</p></section>'
        '<article class="panel"><div class="chat-box" id="chatbox"></div>'
        '<div class="chat-input"><input id="chatmsg" placeholder="ex : recommande-moi quoi faire aujourd\'hui">'
        '<button class="btn btn-primary" type="button" onclick="sendChat()">Envoyer</button></div></article>'
        "</main>"
        "<script>"
        "async function sendChat(){var i=document.getElementById('chatmsg');var m=i.value.trim();if(!m)return;"
        "var b=document.getElementById('chatbox');b.innerHTML+='<div class=\"chat-msg user\">'+m.replace(/</g,'&lt;')+'</div>';i.value='';"
        "var r=await fetch('/chat/message',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:'message='+encodeURIComponent(m)});"
        "var j=await r.json();b.innerHTML+='<div class=\"chat-msg bot\">'+j.reply+'</div>';b.scrollTop=b.scrollHeight;}"
        "document.getElementById('chatmsg').addEventListener('keydown',function(e){if(e.key==='Enter')sendChat();});"
        "</script>"
    )
    return page("Assistant IA", body, user)


def compte_form_html(user, companies, error="", values=None):
    values = values or {}

    def val(name):
        return esc(values.get(name, [""])[0])

    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    options = "".join(
        '<option value="' + str(c["id"]) + '"' + (" selected" if str(c["id"]) == values.get("societe", [""])[0] else "") + ">" + esc(c["name"]) + "</option>"
        for c in companies
    )
    body = (
        '<main class="wrap"><section class="hero" style="padding:44px 0 20px"><span class="eyebrow">Administration</span>'
        "<h1>Ajouter un employé</h1>"
        '<p class="sub">Crée la fiche employé et son compte (rôle : employé = lecture seule de sa société, responsable = sa société en édition, admin = tout). Mot de passe haché, jamais en clair.</p>'
        '<div style="margin-top:14px"><a class="btn" href="/">← Tableau de bord</a></div></section>'
        '<article class="panel" style="max-width:600px">' + err
        + '<form method="post" action="/compte/nouveau"><div class="form-grid">'
        '<label>Société *<select name="societe">' + options + "</select></label>"
        '<label>Rôle<select name="role"><option value="employe">employé</option><option value="responsable">responsable</option><option value="admin">admin</option></select></label>'
        '<label>Nom complet *<input name="nom" value="' + val("nom") + '" required></label>'
        '<label>Poste<input name="poste" value="' + val("poste") + '"></label>'
        '<label>Email<input name="email" type="email" value="' + val("email") + '"></label>'
        '<label>Nom d\'utilisateur *<input name="username" value="' + val("username") + '" required></label>'
        '<label>Mot de passe *<input name="password" type="password" required></label>'
        '<button class="btn btn-primary" type="submit">Créer le compte</button>'
        "</div></form></article></main>"
    )
    return page("Ajouter un employé", body, user)


def simple_message_page(title, message, user):
    return page(title, '<main class="wrap"><section class="hero" style="padding:60px 0"><h1>' + esc(title) + "</h1><p class=\"sub\">" + esc(message) + '</p><p><a class="btn" href="/">← Accueil</a></p></section></main>', user)


FICHE_FIELDS = [
    ("name", "Nom de la société", "text"),
    ("forme_juridique", "Forme juridique (SARL, SA…)", "text"),
    ("secteur", "Secteur d'activité", "text"),
    ("capital", "Capital social (MAD)", "number"),
    ("rc", "N° Registre de commerce (RC)", "text"),
    ("ice", "ICE (15 chiffres)", "text"),
    ("nif", "NIF (taxe professionnelle)", "text"),
    ("cnss", "N° CNSS", "text"),
    ("patente", "Patente (TP)", "text"),
    ("date_creation", "Date de création", "date"),
    ("adresse", "Adresse complète", "text"),
    ("ville", "Ville", "text"),
    ("region", "Région", "text"),
    ("telephone", "Téléphone", "text"),
    ("email", "Email", "email"),
    ("site_web", "Site web", "text"),
    ("banque", "Banque", "text"),
    ("agence", "Agence bancaire", "text"),
    ("rib", "RIB", "text"),
    ("statut", "Statut", "statut"),
    ("couleur", "Couleur de marque (ex: #c9f24b)", "text"),
    ("description", "Description", "textarea"),
    ("objectif_ca", "Objectif CA mensuel (MAD)", "number"),
]


def societe_edit_html(user, c, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    fields = []
    for key, label, typ in FICHE_FIELDS:
        v = esc(c[key]) if c[key] is not None else ""
        if typ == "textarea":
            fields.append('<label class="full">' + label + "<textarea name=\"" + key + "\" rows=\"3\">" + v + "</textarea></label>")
        elif typ == "statut":
            opts = "".join('<option value="' + s + '"' + (" selected" if c["statut"] == s else "") + ">" + s + "</option>" for s in ("active", "en pause", "fermée"))
            fields.append('<label>' + label + '<select name="statut">' + opts + "</select></label>")
        else:
            fields.append('<label>' + label + '<input name="' + key + '" type="' + typ + '" value="' + v + '"></label>')
    logo_html = ('<div><img src="/societe/logo?id=' + str(c["id"]) + '" style="max-height:56px;border-radius:10px"></div>' if c["logo"] else "") + '<p class="muted">Logo actuel affiché ci-dessus (laisser vide pour ne pas changer).</p>'
    body = (
        '<main class="wrap"><section class="hero" style="padding:40px 0 16px"><span class="eyebrow">Fiche société — admin</span>'
        "<h1>Modifier : " + esc(c["name"]) + "</h1>"
        '<div><a class="btn btn-small" href="/societe?id=' + str(c["id"]) + '">← Retour à la fiche</a></div></section>'
        '<article class="panel"><form method="post" action="/societe/editer" enctype="multipart/form-data"><div class="form-grid">'
        '<input type="hidden" name="id" value="' + str(c["id"]) + '">'
        + "".join(fields)
        + '<label class="full">Logo (image png/jpg, optionnel)' + logo_html + '<input type="file" name="logo" accept="image/*"></label>'
        + "</div>" + err + '<button class="btn btn-primary" type="submit" style="margin-top:12px">Enregistrer la fiche</button></form></article></main>'
    )
    return page("Modifier la fiche — " + c["name"], body, user)


def compta_tabs(active, societe, mois):
    qs = ""
    parts = []
    if societe:
        parts.append("societe=" + str(societe))
    if mois:
        parts.append("mois=" + mois)
    if parts:
        qs = "?" + "&".join(parts)
    items = [("Vue d'ensemble", "/compta"), ("Journal", "/compta/journal"), ("Grand livre", "/compta/grand-livre"), ("Balance", "/compta/balance"), ("TVA", "/compta/tva"), ("CPC", "/compta/cpc"), ("Balance âgée", "/compta/balance-agee"), ("Plan comptable", "/compta/plan"), ("Écriture OD", "/compta/ecriture"), ("Importer Sage", "/compta/import")]
    return '<div class="compta-nav">' + "".join('<a class="' + ("on" if name == active else "") + '" href="' + href + qs + '">' + name + "</a>" for name, href in items) + "</div>"


def compta_filters(companies, societe, mois, action, admin):
    opts = ""
    if admin:
        opts += '<option value="groupe"' + (" selected" if str(societe) == "groupe" else "") + '>Groupe consolidé</option>'
    opts += "".join('<option value="%d"%s>%s</option>' % (c["id"], " selected" if str(c["id"]) == str(societe) else "", esc(c["name"])) for c in companies)
    return (
        '<form method="get" action="' + action + '" class="filters" style="margin-bottom:14px">'
        '<select name="societe">' + opts + "</select>"
        '<input type="month" name="mois" value="' + esc(mois or "") + '">'
        '<button class="btn btn-primary btn-small" type="submit">Filtrer</button></form>'
    )


def compta_page(user, title, active, societe, mois, action, companies, body, admin):
    inner = (
        '<main class="wrap"><section class="hero" style="padding:36px 0 10px"><span class="eyebrow">Comptabilité</span>'
        "<h1>" + esc(title) + "</h1></section>"
        + compta_filters(companies, societe, mois, action, admin)
        + compta_tabs(active, societe, mois)
        + body + "</main>"
    )
    return page("Comptabilité — " + title, inner, user)


def compta_overview_body(data):
    s = str(data.get("societe", "groupe"))
    m = data.get("mois", "")
    cards = (
        '<div class="stats" style="grid-template-columns:repeat(5,1fr)">'
        '<a class="stat" href="/compta/detail-ca?societe=' + s + "&mois=" + esc(m) + '"><div class="num">' + fmt_mad(data["ca"]) + '</div><div class="lbl">CA du mois (HT) — détail des factures</div></a>'
        '<a class="stat" href="/compta/detail-depenses?societe=' + s + "&mois=" + esc(m) + '"><div class="num">' + fmt_mad(data["depenses"]) + '</div><div class="lbl">Dépenses (HT) — détail des factures</div></a>'
        '<a class="stat" href="/compta/cpc?societe=' + s + "&mois=" + esc(m) + '"><div class="num">' + fmt_mad(data["resultat"]) + '</div><div class="lbl">Résultat (CPC) — voir le détail</div></a>'
        '<a class="stat" href="/compta/tva?societe=' + s + "&mois=" + esc(m) + '"><div class="num">' + fmt_mad(data["tva_due"]) + '</div><div class="lbl">TVA due — déclaration</div></a>'
        '<a class="stat" href="/compta/grand-livre?societe=' + s + '&compte=5121"><div class="num">' + fmt_mad(data["banque"]) + '</div><div class="lbl">Trésorerie (5121) — grand livre</div></a>'
        "</div>"
    )
    return (
        cards
        + '<div class="two-col">'
        + '<div class="chart-card"><h3>CA des 3 derniers mois (MAD, HT)</h3>' + data["chart_ca"] + "</div>"
        + '<div class="chart-card"><h3>Résultat cumulé (MAD)</h3>' + data["chart_res"] + "</div>"
        + "</div>"
        + '<article class="panel"><div class="panel-head"><h2>Dernières écritures</h2><a class="btn btn-small" href="/compta/journal">Tout le journal</a></div>'
        + data["last_entries"] + "</article>"
    )


def entries_table_html(entries, limit=0):
    rows = []
    for e in (entries[:limit] if limit else entries):
        src = e.get("src_link") or esc(str(e.get("source", "")))
        for i, l in enumerate(e["lines"]):
            rows.append(
                "<tr>"
                + ('<td rowspan="' + str(len(e["lines"])) + '">' + esc(e["date"]) + "</td>" if i == 0 else "")
                + ('<td rowspan="' + str(len(e["lines"])) + '">' + esc(e["journal"]) + "</td>" if i == 0 else "")
                + ('<td rowspan="' + str(len(e["lines"])) + '">' + esc(e["piece"]) + "</td>" if i == 0 else "")
                + ('<td rowspan="' + str(len(e["lines"])) + '">' + esc(e["label"]) + "</td>" if i == 0 else "")
                + ('<td rowspan="' + str(len(e["lines"])) + '" class="src">' + src + "</td>" if i == 0 else "")
                + "<td>" + esc(l["account_code"]) + "</td><td>" + esc(l["label"]) + "</td>"
                + "<td>" + (fmt_mad(l["debit"]) if l["debit"] else "") + "</td><td>" + (fmt_mad(l["credit"]) if l["credit"] else "") + "</td></tr>"
            )
    if not rows:
        rows = ['<tr><td colspan="9" class="muted">Aucune écriture.</td></tr>']
    return ("<table><thead><tr><th>Date</th><th>Journal</th><th>Pièce</th><th>Libellé</th><th>Source</th><th>Compte</th><th>Ligne</th><th>Débit</th><th>Crédit</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def balance_table_html(rows, societe="", mois=""):
    qs = ""
    parts = []
    if societe:
        parts.append("societe=" + str(societe))
    if mois:
        parts.append("mois=" + mois)
    qs = ("?" + "&".join(parts) + "&") if parts else "?"
    body_rows = []
    for r in rows:
        solde_cls = "solde-pos" if r["solde"] >= 0 else "solde-neg"
        body_rows.append(
            '<tr><td><a href="/compta/grand-livre' + qs + "compte=" + esc(r["code"]) + '"><strong>' + esc(r["code"]) + "</strong></a></td><td>" + esc(r["name"]) + "</td><td>" + esc(r["classe"]) + "</td>"
            "<td>" + fmt_mad(r["d"]) + "</td><td>" + fmt_mad(r["c"]) + '</td><td class="' + solde_cls + '">' + fmt_mad(r["solde"]) + "</td></tr>"
        )
    if not body_rows:
        body_rows = ['<tr><td colspan="6" class="muted">Aucune écriture.</td></tr>']
    return "<table><thead><tr><th>Compte (voir le grand livre)</th><th>Libellé</th><th>Classe</th><th>Débit</th><th>Crédit</th><th>Solde</th></tr></thead><tbody>" + "".join(body_rows) + "</tbody></table>"


def cpc_html_body(cpc):
    return (
        '<article class="panel"><table><tbody>'
        "<tr><td>Produits (classe 7)</td><td><strong>" + fmt_mad(cpc["produits"]) + "</strong></td></tr>"
        "<tr><td>Charges (classe 6)</td><td>" + fmt_mad(cpc["charges"]) + "</td></tr>"
        '<tr><td><strong>Résultat (bénéfice)</strong></td><td class="' + ("solde-pos" if cpc["resultat"] >= 0 else "solde-neg") + '"><strong>' + fmt_mad(cpc["resultat"]) + "</strong></td></tr>"
        "</tbody></table></article>"
    )


def tva_html_body(t, societe="", mois=""):
    s = str(societe)
    actions = (
        '<div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">'
        + '<a class="btn btn-small" href="/compta/detail-ca?societe=' + s + "&mois=" + esc(mois) + '">Factures émises (TVA collectée)</a>'
        + '<a class="btn btn-small" href="/compta/detail-depenses?societe=' + s + "&mois=" + esc(mois) + '">Factures reçues (TVA récupérable)</a>'
        + '<a class="btn btn-small" href="/compta/journal?societe=' + s + "&mois=" + esc(mois) + '">Journal du mois</a>'
        + '<a class="btn btn-small" href="/compta/grand-livre?societe=' + s + "&mois=" + esc(mois) + '&compte=4441">Grand livre 4441</a>'
        + '<a class="btn btn-small" href="/compta/grand-livre?societe=' + s + "&mois=" + esc(mois) + '&compte=3441">Grand livre 3441</a></div>'
    )
    return (
        '<article class="panel"><table><tbody>'
        "<tr><td>TVA collectée (4441)</td><td>" + fmt_mad(t["collectee"]) + "</td></tr>"
        "<tr><td>TVA récupérable (3441)</td><td>" + fmt_mad(t["recuperable"]) + "</td></tr>"
        '<tr><td><strong>TVA due à l\'État</strong></td><td class="solde-pos"><strong>' + fmt_mad(t["due"]) + "</strong></td></tr>"
        + "</tbody></table><p class=\"muted\">Taux Maroc 2026 : 20 % (et 10 % réduit). Déclaration Simpl-TVA mensuelle/trimestrielle.</p>" + actions + "</article>"
    )


def agee_html_body(rows):
    buckets = ["Échue", "0-30 jours", "30-60 jours", "> 60 jours", "Sans échéance"]
    out = []
    for b in buckets:
        sub = [r for r in rows if r["bucket"] == b]
        if not sub:
            continue
        out.append("<h2 style=\"margin-top:16px\">" + b + " (" + str(len(sub)) + ")</h2><table><thead><tr><th>Type</th><th>Qui</th><th>N°</th><th>Statut</th><th>Échéance</th><th>TTC</th></tr></thead><tbody>")
        for r in sub:
            num = esc(r["numero"])
            if r.get("company_id"):
                num = '<a href="/societe?id=' + str(r["company_id"]) + '#factures">' + num + "</a>"
            if r.get("document_id"):
                num += ' <a class="btn btn-small" href="/document?id=' + str(r["document_id"]) + '">source</a>'
            out.append("<tr><td>" + esc(r["type"]) + "</td><td>" + esc(r["qui"]) + "</td><td class=\"src\">" + num + "</td><td>" + invoice_badge(r["statut"]) + "</td><td>" + esc(r["echeance"] or "—") + "</td><td>" + fmt_mad(r["ttc"]) + "</td></tr>")
        out.append("</tbody></table>")
    if not out:
        out = ['<p class="muted">Aucune créance en attente.</p>']
    return '<article class="panel">' + "".join(out) + "</article>"


def plan_html_body(accounts, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    rows = "".join("<tr><td><strong>" + esc(a["code"]) + "</strong></td><td>" + esc(a["name"]) + "</td><td>" + esc(a["classe"]) + "</td><td>" + esc(a["type"]) + "</td></tr>" for a in accounts)
    return (
        '<article class="panel"><table><thead><tr><th>Compte</th><th>Libellé</th><th>Classe</th><th>Type</th></tr></thead><tbody>' + rows + "</tbody></table></article>"
        + '<details class="form"><summary>+ Ajouter un compte</summary><form method="post" action="/compta/plan" class="form-grid">'
        '<label>Code<input name="code" required></label><label>Libellé<input name="name" required></label>'
        '<label>Classe (1-7)<input name="classe" required></label>'
        '<label>Type<select name="type"><option>actif</option><option>passif</option><option>charge</option><option>produit</option><option>autre</option></select></label>'
        + err + '<button class="btn btn-primary" type="submit">Ajouter</button></form></details>'
    )


def ecriture_form_html(user, companies, societe, accounts, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    c_opts = "".join('<option value="%d"%s>%s</option>' % (c["id"], " selected" if str(c["id"]) == str(societe) else "", esc(c["name"])) for c in companies)
    a_opts = "".join('<option value="' + esc(a["code"]) + '">' + esc(a["code"]) + " — " + esc(a["name"]) + "</option>" for a in accounts)
    body = (
        '<article class="panel" style="max-width:760px"><form method="post" action="/compta/ecriture">' + err
        + '<div class="form-grid">'
        '<label>Société<select name="societe">' + c_opts + "</select></label>"
        '<label>Date<input name="date" type="date" required></label>'
        '<label>Journal<input name="journal" value="OD" required></label>'
        '<label>Pièce<input name="piece" required></label>'
        '<label class="full">Libellé<input name="label" required></label>'
        "</div>"
        + '<table id="lines"><thead><tr><th>Compte</th><th>Libellé ligne</th><th>Débit</th><th>Crédit</th><th></th></tr></thead><tbody>'
        + '<tr><td><select name="compte">' + a_opts + "</select></td><td><input name=\"libelle_ligne\"></td><td><input name=\"debit\" type=\"number\" step=\"0.01\" value=\"0\"></td><td><input name=\"credit\" type=\"number\" step=\"0.01\" value=\"0\"></td><td></td></tr>"
        + '<tr><td><select name="compte">' + a_opts + "</select></td><td><input name=\"libelle_ligne\"></td><td><input name=\"debit\" type=\"number\" step=\"0.01\" value=\"0\"></td><td><input name=\"credit\" type=\"number\" step=\"0.01\" value=\"0\"></td><td></td></tr>"
        + "</tbody></table>"
        + '<button class="btn btn-small" type="button" onclick="addLine()">+ ligne</button>'
        + '<p class="muted">Contrôle automatique : total débit = total crédit.</p>'
        + '<button class="btn btn-primary" type="submit">Enregistrer l\'écriture</button></form></article>'
        + "<script>function addLine(){var t=document.querySelector('#lines tbody');var r=t.rows[0].cloneNode(true);t.appendChild(r);}</script>"
    )
    return body


def import_list_html(user, files, batches, companies, error=""):
    err = '<p class="error">' + esc(error) + "</p>" if error else ""
    rows = "".join(
        '<tr><td><a href="/compta/import/apercu?batch=' + str(b["id"]) + '"><strong>' + esc(b["filename"]) + "</strong></a></td><td>" + esc(b["fmt"]) + "</td><td>" + str(b["nb_lignes"]) + "</td><td>" + str(b["nb_pieces"]) + "</td>"
        + '<td><span class="badge ' + ("done" if b["statut"] == "importé" else ("doing" if b["statut"] == "en attente" else "todo")) + '">' + esc(b["statut"]) + "</span></td>"
        + '<td><a class="btn btn-small" href="/compta/import/apercu?batch=' + str(b["id"]) + '">Aperçu</a></td></tr>'
        for b in batches
    ) or '<tr><td colspan="6" class="muted">Aucun import.</td></tr>'
    c_opts = "".join('<option value="%d">%s</option>' % (c["id"], esc(c["name"])) for c in companies)
    files_rows = "".join(
        "<tr><td><strong>" + esc(f) + '</strong></td><td><form method="post" action="/compta/import" style="display:flex;gap:6px;align-items:center">'
        '<input type="hidden" name="existing" value="' + esc(f) + '">'
        '<select name="societe">' + c_opts + "</select>"
        '<button class="btn btn-primary btn-small" type="submit">Importer ce fichier</button></form></td></tr>'
        for f in files
    ) or '<tr><td colspan="2" class="muted">Dossier imports/ vide — déposez un .mae ici.</td></tr>'
    return (
        '<article class="panel"><div class="panel-head"><h2>Fichiers déposés dans portail/imports/ (un clic pour importer)</h2></div><table><thead><tr><th>Fichier</th><th>Action</th></tr></thead><tbody>' + files_rows + "</tbody></table>"
        '<p class="muted">Ou uploader directement :</p>'
        '<form method="post" action="/compta/import" enctype="multipart/form-data" class="filters">'
        '<select name="societe">' + c_opts + "</select>"
        '<input type="file" name="file" required>'
        '<button class="btn btn-primary btn-small" type="submit">Parser (.mae / csv / txt)</button></form>' + err + "</article>"
        '<article class="panel"><div class="panel-head"><h2>Lots d\'import</h2></div><table><thead><tr><th>Fichier</th><th>Format</th><th>Lignes</th><th>Pièces</th><th>Statut</th><th></th></tr></thead><tbody>' + rows + "</tbody></table></article>"
    )


def import_preview_html(user, batch, entries, errors):
    rows = []
    for e in entries:
        rows.append(
            "<tr><td>" + esc(e["date"]) + "</td><td>" + esc(e["journal"]) + "</td><td>" + esc(e["piece"]) + "</td><td>" + esc(e["label"]) + "</td>"
            "<td>" + str(len(e["lines"])) + "</td><td>" + fmt_mad(e["debit"]) + "</td><td>" + fmt_mad(e["credit"]) + "</td>"
            + '<td class="' + ("ok" if e["équilibrée"] else "ko") + '">' + ("équilibrée" if e["équilibrée"] else "DÉSÉQUILIBRÉE") + "</td></tr>"
        )
    err_html = "".join('<div class="alert">' + esc(e) + "</div>" for e in errors) or '<p class="muted">Aucune erreur.</p>'
    return (
        '<article class="panel"><div class="panel-head"><h2>Lot #' + str(batch["id"]) + " — " + esc(batch["filename"]) + " (" + esc(batch["fmt"]) + ")</h2></div>"
        "<table><thead><tr><th>Date</th><th>Journal</th><th>Pièce</th><th>Libellé</th><th>Lignes</th><th>Débit</th><th>Crédit</th><th>Contrôle</th></tr></thead><tbody>"
        + ("".join(rows) or '<tr><td colspan="8" class="muted">Aucune pièce.</td></tr>')
        + "</tbody></table></article>"
        + '<article class="panel"><div class="panel-head"><h2>Erreurs / avertissements</h2></div>' + err_html + "</article>"
        + '<form method="post" action="/compta/import/valider" style="display:flex;gap:8px">'
        '<input type="hidden" name="batch" value="' + str(batch["id"]) + '">'
        '<button class="btn btn-primary" type="submit">Valider et écrire au journal</button>'
        '<a class="btn" href="/compta/import">Annuler</a></form>'
    )


def detail_table_html(rows, total):
    trs = []
    for i in rows:
        src = '<a class="btn btn-small" href="/document?id=' + str(i["document_id"]) + '">source</a>' if i["document_id"] else '<span class="muted">saisie manuelle</span>'
        num = ('<a href="/document?id=' + str(i["document_id"]) + '"><strong>' + esc(i["numero"]) + "</strong></a>") if i["document_id"] else ("<strong>" + esc(i["numero"]) + "</strong>")
        trs.append(
            "<tr><td>" + esc(i["company_name"]) + "</td><td>" + invoice_badge(i["statut"]) + "</td><td class=\"src\">" + num + "</td><td>" + esc(i["fournisseur"] or "—") + "</td><td>" + esc(i["prestation"]) + src + "</td>"
            "<td>" + esc(i["date"] or "—") + "</td><td>" + esc(i["echeance"] or "—") + "</td>"
            "<td>" + fmt_mad(i["ht"]) + "</td><td>" + fmt_mad(i["tva"]) + "</td><td><strong>" + fmt_mad(i["ttc"]) + "</strong></td></tr>"
        )
    if not trs:
        trs = ['<tr><td colspan="10" class="muted">Aucune facture ce mois-ci.</td></tr>']
    return (
        "<table><thead><tr><th>Société</th><th>Statut</th><th>N°</th><th>Fournisseur / Client</th><th>Prestation</th><th>Date</th><th>Échéance</th><th>HT</th><th>TVA</th><th>TTC</th></tr></thead><tbody>"
        + "".join(trs)
        + '</tbody><tfoot><tr><td colspan="7"><strong>Total HT</strong></td><td><strong>' + fmt_mad(total) + " MAD</strong></td><td colspan=\"2\"></td></tr></tfoot></table>"
    )


def search_html(user, q, groups):
    total = sum(len(rows) for _t, rows in groups if rows)
    parts = [
        '<main class="wrap"><section class="hero" style="padding:36px 0 12px"><span class="eyebrow">Recherche globale</span>'
        "<h1>Résultats pour « " + esc(q) + " »</h1>"
        '<p class="sub">' + str(total) + " résultat(s) — cliquez sur une ligne pour ouvrir sa source.</p>"
        '<form action="/recherche" method="get" style="margin-top:8px"><input type="search" name="q" value="' + esc(q) + '" placeholder="n° de facture, société, tâche, document…" style="width:min(460px,100%);padding:10px 16px;border-radius:999px;border:1px solid var(--border);background:var(--surface)" autofocus></form></section>'
    ]
    for title, rows in groups:
        if not rows:
            continue
        items = "".join('<a class="reco" href="' + href + '"><strong>' + t + "</strong>" + ('<br><span class="muted">' + sub + "</span>" if sub else "") + "</a>" for href, t, sub in rows)
        parts.append('<article class="panel"><div class="panel-head"><h2>' + esc(title) + ' <span class="muted">(' + str(len(rows)) + ")</span></h2></div>" + items + "</article>")
    if not total:
        parts.append('<article class="panel"><p class="muted">Aucun résultat pour « ' + esc(q) + ' ». Essayez un n° de facture, un nom de société, un titre de tâche ou de document…</p></article>')
    parts.append("</main>")
    return page("Recherche : " + q, "".join(parts), user)


def start_html(user):
    steps = (
        '<article class="panel"><div class="panel-head"><h2>🧭 Par où commencer ?</h2></div><ol class="steps">'
        "<li><strong>Créer la société mère</strong> (AZER ADVISERS SARL AU) avec le formulaire ci-dessous, puis <strong>chaque filiale une par une</strong> (même formulaire — la 1ʳᵉ société créée devient la société mère).</li>"
        "<li><strong>Créer les comptes de connexion</strong> : bouton « + Employé » en haut à droite, ou en ligne de commande :<br><code>python3 ajouter_employe.py --username resp1 --password … --nom \"Nom Prénom\" --societe 2 --role responsable</code></li>"
        "<li><strong>Sur chaque page société</strong> (cliquez sur le nom de la société dans le tableau de bord) : complétez la <strong>fiche</strong> (bouton ✏️, admin seul : RC, ICE, NIF, banque, RIB, logo…), ajoutez <strong>clients</strong>, <strong>factures</strong> (saisie ou import PDF → lecture OCR), <strong>missions + tâches</strong>, <strong>documents juridiques</strong>.</li>"
        "<li><strong>Comptabilité</strong> (menu haut) : le CA et les dépenses se calculent automatiquement depuis les factures ; déposez les exports Sage <code>.mae</code> dans <code>portail/imports/</code> puis onglet « Importer Sage » → aperçu → valider.</li>"
        "<li><strong>Recherche</strong> : la barre en haut à droite retrouve tout instantanément (société, n° de facture, tâche, document…).</li>"
        "<li><strong>Sécurité</strong> : changez le mot de passe admin tout de suite :<br><code>python3 ajouter_employe.py --username admin --password NOUVEAU_MDP --nom \"Admin\" --societe 1 --role admin</code> (met à jour le compte existant).</li>"
        "</ol></article>"
    )
    form = (
        '<article class="panel"><div class="panel-head"><h2>➕ Ajouter une société (vous le faites une par une)</h2></div>'
        '<form method="post" action="/societe/nouvelle"><div class="form-grid">'
        '<label class="full">Nom de la société<input name="name" required placeholder="ex. AZER ADVISERS SARL AU"></label>'
        '<label>Secteur<input name="secteur" placeholder="Conseil de gestion…"></label>'
        '<label>Ville<input name="ville" placeholder="Kénitra"></label>'
        '<label>ICE<input name="ice" placeholder="003…"></label>'
        '<label>Objectif CA mensuel (MAD)<input name="objectif_ca" type="number" step="0.01" value="0"></label>'
        '</div><p class="muted">La fiche complète (RC, NIF, banque, RIB, logo, contact…) se remplplit ensuite sur la page de la société avec le bouton ✏️.</p>'
        '<button class="btn btn-primary" type="submit">Créer la société</button></form></article>'
    )
    body = (
        '<main class="wrap"><section class="hero"><span class="eyebrow">Bienvenue</span>'
        "<h1>Le portail démarre <strong>vide</strong> —<br>vous ajoutez vos sociétés une par une.</h1>"
        '<p class="sub">Aucune donnée de démonstration : créez vos vraies sociétés avec leurs vraies coordonnées. Connexion initiale : <code>admin</code> / <code>admin123</code> (à changer, étape 6).</p></section>'
        '<div class="two-col">' + steps + form + "</div></main>"
    )
    return page("Bienvenue — AZER Portail", body, user)


def hub_html(user, rows):
    cards = []
    for r in rows:
        badge = '<span class="badge st-emise">Société mère</span>' if r["is_mother"] else '<span class="badge">Filiale</span>'
        logo = '<img src="/societe/logo?id=%d" alt="" style="max-height:34px;border-radius:8px;margin-bottom:6px">' % r["id"] if r["logo"] else ""
        late = " (%d en retard)" % r["late"] if r["late"] else ""
        stats = (
            '<div class="hub-stats"><span>CA mois <strong>%s</strong></span><span>%d mission(s) en cours</span>'
            "<span>%d tâche(s) ouverte(s)%s</span><span>%d facture(s) en attente</span><span>%d document(s)</span></div>"
            % (fmt_mad(r["ca"]), r["missions"], r["open_t"], late, r["imp_n"], r["docs"])
        )
        cards.append(
            '<a class="hub-card%s" href="/societe?id=%d">%s<div class="hub-name">%s</div>%s'
            '<div class="muted" style="font-size:12.5px">%s · %s</div>%s<span style="color:var(--muted);font-size:12px">Entrer →</span></a>'
            % (" mother" if r["is_mother"] else "", r["id"], logo, esc(r["name"]), badge, esc(r["secteur"] or "—"), esc(r["ville"] or "—"), stats)
        )
    body = (
        '<main class="wrap"><section class="hero"><span class="eyebrow">Portail groupe — AZER ADVISERS</span>'
        "<h1>Connectez-vous à la société de votre choix</h1>"
        '<p class="sub">La société mère est en premier. Cliquez sur une société pour entrer dans son espace : fiche, missions &amp; planning, tâches, factures, juridique, documents, comptabilité. (Les responsables arrivent directement dans leur propre société.)</p>'
        '<div class="hero-actions"><a class="btn btn-primary" href="/">Tableau de bord groupe (KPIs)</a><a class="btn" href="/compta?societe=groupe">Comptabilité consolidée</a></div></section>'
        '<div class="hub-grid">' + "".join(cards) + "</div></main>"
    )
    return page("Choisir une société", body, user)
