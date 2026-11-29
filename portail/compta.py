import re
from datetime import datetime

from db import day_offset

DEFAULT_ACCOUNTS = [
    ("411", "Clients", "4", "actif"),
    ("401", "Fournisseurs", "4", "passif"),
    ("4441", "TVA collectée", "4", "passif"),
    ("3441", "TVA récupérable", "4", "actif"),
    ("5121", "Banque", "5", "actif"),
    ("6111", "Achats de marchandises", "6", "charge"),
    ("613", "Services extérieurs", "6", "charge"),
    ("616", "Primes d'assurance", "6", "charge"),
    ("621", "Personnel intérimaire", "6", "charge"),
    ("622", "Rémunérations d'intermédiaires", "6", "charge"),
    ("64", "Charges de personnel", "6", "charge"),
    ("7011", "Ventes de marchandises", "7", "produit"),
    ("7071", "Prestations de services (conseil)", "7", "produit"),
    ("7087", "Prestations diverses", "7", "produit"),
]


def seed_accounts(db):
    for code, name, classe, typ in DEFAULT_ACCOUNTS:
        db.execute(
            "INSERT OR IGNORE INTO accounts (code, name, classe, type) VALUES (?, ?, ?, ?)",
            (code, name, classe, typ),
        )


def ensure_account(db, code):
    code = str(code).strip()
    if not code:
        raise ValueError("Compte vide")
    row = db.execute("SELECT code FROM accounts WHERE code = ?", (code,)).fetchone()
    if row:
        return code
    classe = code[0] if code[0].isdigit() else ""
    typ = {"1": "actif", "2": "actif", "3": "actif", "4": "passif", "5": "actif", "6": "charge", "7": "produit"}.get(classe, "autre")
    db.execute("INSERT INTO accounts (code, name, classe, type) VALUES (?, ?, ?, ?)", (code, "Compte " + code, classe, typ))
    return code


def post_entry(db, company_id, date, journal, piece, label, lines, source="manuel", invoice_id=None, batch_id=None):
    total_d = round(sum(float(d) for _, d, _, _ in lines), 2)
    total_c = round(sum(float(c) for _, _, c, _ in lines), 2)
    if abs(total_d - total_c) > 0.01:
        raise ValueError("Écriture non équilibrée (débit %.2f ≠ crédit %.2f)" % (total_d, total_c))
    cur = db.execute(
        "INSERT INTO entries (company_id, date, journal, piece, label, source, invoice_id, batch_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (company_id, date or day_offset(0), journal, piece, label, source, invoice_id, batch_id, day_offset(0)),
    )
    eid = cur.lastrowid
    for code, debit, credit, lbl in lines:
        ensure_account(db, code)
        db.execute(
            "INSERT INTO entry_lines (entry_id, account_code, debit, credit, label) VALUES (?, ?, ?, ?, ?)",
            (eid, str(code).strip(), round(float(debit or 0), 2), round(float(credit or 0), 2), lbl or ""),
        )
    return eid


def post_invoice(db, inv, company_name):
    ttc = float(inv["ttc"] or 0)
    ht = float(inv["ht"] or 0)
    tva = float(inv["tva"] or 0)
    piece = inv["numero"] or ("INV-%d" % inv["id"])
    label = (inv["prestation"] or inv["fournisseur"] or "Facture")[:60]
    if inv["type"] == "emise":
        lines = [
            ("411", ttc, 0, "Client — " + company_name),
            ("7071", 0, ht, label),
            ("4441", 0, tva, "TVA 20%"),
        ]
        journal = "VTE"
    else:
        lines = [
            ("6111", ht, 0, label),
            ("3441", tva, 0, "TVA récupérable 20%"),
            ("401", 0, ttc, "Fournisseur — " + (inv["fournisseur"] or "")),
        ]
        journal = "ACH"
    post_entry(db, inv["company_id"], inv["date"], journal, piece, label, lines, source="facture", invoice_id=inv["id"])
    if inv["statut"] == "payée" and ttc:
        if inv["type"] == "emise":
            rlines = [("5121", ttc, 0, "Encaissement " + piece), ("411", 0, ttc, "Règlement client " + piece)]
        else:
            rlines = [("401", ttc, 0, "Règlement fournisseur " + piece), ("5121", 0, ttc, "Paiement " + piece)]
        post_entry(db, inv["company_id"], inv["date"], "BNQ", piece, "Règlement " + label, rlines, source="facture", invoice_id=inv["id"])


def rebuild_from_invoices(db):
    db.execute("DELETE FROM entry_lines WHERE entry_id IN (SELECT id FROM entries WHERE source = 'facture')")
    db.execute("DELETE FROM entries WHERE source = 'facture'")
    for inv in db.execute("SELECT * FROM invoices ORDER BY date, id").fetchall():
        cname = db.execute("SELECT name FROM companies WHERE id = ?", (inv["company_id"],)).fetchone()["name"]
        post_invoice(db, inv, cname)


def _entries_where(company_id, month):
    sql = "SELECT e.* FROM entries e WHERE 1=1"
    params = []
    if company_id:
        sql += " AND e.company_id = ?"
        params.append(company_id)
    if month:
        sql += " AND e.date LIKE ?"
        params.append(month + "-%")
    sql += " ORDER BY e.date, e.id"
    return sql, params


def journal(db, company_id, month):
    sql, params = _entries_where(company_id, month)
    entries = db.execute(sql, params).fetchall()
    out = []
    for e in entries:
        lines = db.execute("SELECT * FROM entry_lines WHERE entry_id = ?", (e["id"],)).fetchall()
        out.append(dict(e, lines=[dict(l) for l in lines]))
    return out


def grand_livre(db, account_code, company_id, month):
    sql = (
        "SELECT e.date, e.journal, e.piece, e.label, l.debit, l.credit, l.label AS line_label, e.id AS entry_id "
        "FROM entry_lines l JOIN entries e ON e.id = l.entry_id WHERE l.account_code = ?"
    )
    params = [account_code]
    if company_id:
        sql += " AND e.company_id = ?"
        params.append(company_id)
    if month:
        sql += " AND e.date LIKE ?"
        params.append(month + "-%")
    sql += " ORDER BY e.date, e.id, l.id"
    return db.execute(sql, params).fetchall()


def balance(db, company_id, month, consolidate=False):
    if consolidate:
        sql = (
            "SELECT a.code, a.name, a.classe, a.type, COALESCE(SUM(l.debit),0) AS d, COALESCE(SUM(l.credit),0) AS c "
            "FROM entry_lines l JOIN entries e ON e.id = l.entry_id JOIN accounts a ON a.code = l.account_code "
            "WHERE (e.company_id IN (SELECT id FROM companies WHERE is_mother = 0) OR (e.company_id = 1 AND e.source != 'facture')) "
            "AND e.invoice_id NOT IN (SELECT id FROM invoices WHERE fournisseur LIKE 'AZER ADVISERS%')"
        )
        params = []
    else:
        sql = (
            "SELECT a.code, a.name, a.classe, a.type, COALESCE(SUM(l.debit),0) AS d, COALESCE(SUM(l.credit),0) AS c "
            "FROM entry_lines l JOIN entries e ON e.id = l.entry_id JOIN accounts a ON a.code = l.account_code WHERE e.company_id = ?"
        )
        params = [company_id]
    if month:
        sql += " AND e.date LIKE ?"
        params.append(month + "-%")
    sql += " GROUP BY a.code ORDER BY a.code"
    rows = []
    for r in db.execute(sql, params).fetchall():
        d = dict(r)
        if d["type"] in ("actif", "charge"):
            d["solde"] = round(d["d"] - d["c"], 2)
        else:
            d["solde"] = round(d["c"] - d["d"], 2)
        rows.append(d)
    return rows


def tva(db, company_id, month, consolidate=False):
    bal = balance(db, company_id, month, consolidate)
    by_code = {r["code"]: r for r in bal}
    collectee = by_code.get("4441", {}).get("solde", 0)
    recuperable = by_code.get("3441", {}).get("solde", 0)
    return {"collectee": collectee, "recuperable": recuperable, "due": round(collectee - recuperable, 2)}


def cpc(db, company_id, month, consolidate=False):
    bal = balance(db, company_id, month, consolidate)
    produits = sum(r["solde"] for r in bal if r["classe"] == "7")
    charges = sum(r["solde"] for r in bal if r["classe"] == "6")
    return {"produits": round(produits, 2), "charges": round(charges, 2), "resultat": round(produits - charges, 2)}


def ca_mois(db, company_id, month):
    if company_id:
        return db.execute(
            "SELECT COALESCE(SUM(ht),0) AS s FROM invoices WHERE company_id = ? AND type = 'emise' AND date LIKE ?",
            (company_id, month + "-%"),
        ).fetchone()["s"]
    return db.execute(
        "SELECT COALESCE(SUM(ht),0) AS s FROM invoices i JOIN companies c ON c.id = i.company_id WHERE i.type = 'emise' AND c.is_mother = 0 AND i.date LIKE ?",
        (month + "-%",),
    ).fetchone()["s"]


def depenses_mois(db, company_id, month):
    return db.execute(
        "SELECT COALESCE(SUM(ht),0) AS s FROM invoices WHERE company_id = ? AND type = 'recue' AND date LIKE ?",
        (company_id, month + "-%"),
    ).fetchone()["s"]


def tresorerie(db, company_id):
    row = db.execute(
        "SELECT COALESCE(SUM(l.debit - l.credit),0) AS s FROM entry_lines l JOIN entries e ON e.id = l.entry_id WHERE l.account_code = '5121' AND e.company_id = ?",
        (company_id,),
    ).fetchone()
    return row["s"]


def balance_agee(db, company_id=None):
    today = day_offset(0)
    rows = []
    sql = "SELECT i.*, c.name AS company_name FROM invoices i JOIN companies c ON c.id = i.company_id WHERE i.statut IN ('impayée', 'à venir', 'émise')"
    params = []
    if company_id:
        sql += " AND i.company_id = ?"
        params.append(company_id)
    for i in db.execute(sql, params).fetchall():
        ech = i["echeance"] or ""
        if not ech:
            bucket = "Sans échéance"
        elif ech < today:
            bucket = "Échue"
        elif ech <= day_offset(30):
            bucket = "0-30 jours"
        elif ech <= day_offset(60):
            bucket = "30-60 jours"
        else:
            bucket = "> 60 jours"
        who = i["company_name"] if i["type"] == "emise" else i["fournisseur"]
        rows.append({"type": i["type"], "qui": who, "numero": i["numero"], "ttc": i["ttc"], "echeance": ech, "bucket": bucket, "statut": i["statut"], "company_id": i["company_id"], "document_id": i["document_id"]})
    return rows


def invoices_detail(db, company_id, month, type_, consolidate=False):
    sql = "SELECT i.*, c.name AS company_name FROM invoices i JOIN companies c ON c.id = i.company_id WHERE i.type = ? AND i.date LIKE ?"
    params = [type_, month + "-%"]
    if consolidate:
        sql += " AND c.is_mother = 0"
    elif company_id:
        sql += " AND i.company_id = ?"
        params.append(company_id)
    sql += " ORDER BY i.date, i.id"
    rows = db.execute(sql, params).fetchall()
    total = round(sum(float(r["ht"] or 0) for r in rows), 2)
    return rows, total


MONTHS_RE = re.compile(r"(\d{4})-(\d{2})")


def norm_date(s):
    s = (s or "").strip()
    m = re.match(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})$", s)
    if m:
        d, mo, y = m.groups()
        if len(y) == 2:
            y = "20" + y
        return "%s-%s-%s" % (y, mo.zfill(2), d.zfill(2))
    m = re.match(r"^(\d{2})(\d{2})(\d{2,4})$", s)
    if m:
        d, mo, y = m.groups()
        if len(y) == 2:
            y = "20" + y
        return "%s-%s-%s" % (y, mo, d)
    return ""


def parse_amount(s):
    s = re.sub(r"[^\d.,\-]", "", s or "")
    s = s.replace(",", ".")
    try:
        return round(float(s), 2)
    except ValueError:
        return 0.0


HEADER_MAP = {
    "journal": ["journal", "code journal"],
    "piece": ["pièce", "piece", "n°", "no piece", "numéro pièce", "ref"],
    "compte": ["compte", "n° compte", "account"],
    "libelle": ["libellé", "libelle", "intitulé", "intitule", "description"],
    "montant": ["montant", "amount"],
    "debit": ["débit", "debit"],
    "credit": ["crédit", "credit"],
    "sens": ["sens", "d/c", "s"],
    "date": ["date", "date pièce", "date ecriture"],
    "echeance": ["échéance", "echeance", "date échéance"],
    "societe": ["société", "societe", "dossier", "société mère", "company"],
}


def _detect_delimiter(lines):
    best, best_count = None, 0
    for cand in ("|", ";", "\t", ","):
        count = sum(l.count(cand) for l in lines[:50])
        if count > best_count:
            best, best_count = cand, count
    return best if best_count >= len([l for l in lines[:50] if l.strip()]) * 2 else None


def parse_mae(text):
    lines = [l.rstrip("\r") for l in text.splitlines()]
    lines = [l for l in lines if l.strip()]
    if not lines:
        return "vide", [], []
    delim = _detect_delimiter(lines)
    rows = []
    fmt = "delimite"
    if delim:
        header = [h.strip().lower() for h in lines[0].split(delim)]
        mapping = {}
        for key, kws in HEADER_MAP.items():
            for i, h in enumerate(header):
                if any(k in h for k in kws):
                    mapping[key] = i
                    break
        data_lines = lines[1:] if mapping else lines
        for no, line in enumerate(data_lines, 1):
            parts = [p.strip() for p in line.split(delim)]
            row = {k: "" for k in HEADER_MAP}
            for key, idx in mapping.items():
                if idx < len(parts):
                    row[key] = parts[idx]
            if not row["compte"] and parts:
                row["compte"] = parts[0]
            rows.append((no, row))
    else:
        fmt = "positionnel"
        for no, line in enumerate(lines, 1):
            row = {k: "" for k in HEADER_MAP}
            if no == 1 and not re.search(r"\d{6,}", line):
                row["societe"] = line.strip()
                continue
            rest = line
            m_date = re.search(r"(\d{2}[/\-.]\d{2}[/\-.]\d{2,4}|\d{6,8})", rest)
            if m_date:
                row["date"] = m_date.group(1)
                rest = rest.replace(m_date.group(1), " ", 1)
            m_jp = re.match(r"\s*([A-Za-z]{2,6})\s+(\S+)", rest)
            if m_jp:
                row["journal"] = m_jp.group(1).upper()
                row["piece"] = m_jp.group(2)
                rest = rest[m_jp.end():]
            m_cpt = re.search(r"\b(\d{2}[A-Z0-9]{0,8})\b", rest)
            if m_cpt:
                row["compte"] = m_cpt.group(1)
                rest = rest[: m_cpt.start()] + " " + rest[m_cpt.end():]
            m_amt = re.findall(r"(\d[\d\s\u00a0]*,\d{2}|\d+\.\d{2}|\d{4,})", rest)
            if m_amt:
                row["montant"] = m_amt[-1]
            m_sens = re.search(r"(?<!\S)([DCdc])(?!\S)", rest)
            row["sens"] = m_sens.group(1).upper() if m_sens else ""
            row["libelle"] = line[:60]
            rows.append((no, row))
    parsed = []
    errors = []
    for no, row in rows:
        rec = dict(row)
        rec["line_no"] = no
        rec["date"] = norm_date(row["date"])
        rec["echeance"] = norm_date(row["echeance"])
        rec["compte"] = re.sub(r"[^0-9A-Za-z]", "", row["compte"]).upper()
        if not rec["compte"]:
            errors.append("ligne %d : compte introuvable" % no)
            continue
        if row["debit"] or row["credit"]:
            rec["debit"] = parse_amount(row["debit"])
            rec["credit"] = parse_amount(row["credit"])
            rec["montant"] = rec["debit"] or rec["credit"]
            rec["sens"] = "D" if rec["debit"] else "C"
        else:
            rec["montant"] = parse_amount(row["montant"])
            sens = (row["sens"] or "").upper()
            if sens in ("D", "DEBIT", "DÉBIT"):
                rec["debit"], rec["credit"] = rec["montant"], 0.0
            elif sens in ("C", "CREDIT", "CRÉDIT"):
                rec["debit"], rec["credit"] = 0.0, rec["montant"]
            else:
                rec["debit"], rec["credit"] = rec["montant"], 0.0
                rec["sens"] = "D"
        if not rec["date"]:
            errors.append("ligne %d : date illisible (%r)" % (no, row["date"]))
        if not rec["piece"]:
            rec["piece"] = "IMP-%d" % no
        if not rec["journal"]:
            rec["journal"] = "IMP"
        parsed.append(rec)
    return fmt, parsed, errors


def group_pieces(parsed):
    groups = {}
    order = []
    for r in parsed:
        key = (r["journal"], r["piece"], r["date"])
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(r)
    entries = []
    errors = []
    for key in order:
        lines = groups[key]
        d = round(sum(l["debit"] for l in lines), 2)
        c = round(sum(l["credit"] for l in lines), 2)
        entries.append({
            "journal": key[0],
            "piece": key[1],
            "date": key[2],
            "label": lines[0]["libelle"][:60],
            "lines": lines,
            "debit": d,
            "credit": c,
            "équilibrée": abs(d - c) <= 0.01,
        })
        if abs(d - c) > 0.01:
            errors.append("pièce %s (%s) non équilibrée : D=%.2f C=%.2f" % (key[1], key[2], d, c))
    return entries, errors


def import_lines_to_records(lines):
    recs = []
    for l in lines:
        r = dict(l)
        montant = float(r.get("montant") or 0)
        sens = (r.get("sens") or "").upper()
        if sens in ("C", "CREDIT", "CRÉDIT"):
            r["debit"], r["credit"] = 0.0, montant
        else:
            r["debit"], r["credit"] = montant, 0.0
        recs.append(r)
    return recs
