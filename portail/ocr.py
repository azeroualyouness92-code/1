import os
import re

INVOICE_SAMPLE_TEXT = """FACTURE N° 2025-0147
Fournisseur : ATLAS BUREAUTIQUE SARL
Date : 12/10/2025
Montant HT : 10000.00 MAD
TVA 20% : 2000.00 MAD
Total TTC : 12000.00 MAD
Echeance : 30/11/2025
"""


def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            return _pdf_text(path)
        if ext in (".png", ".jpg", ".jpeg"):
            return _image_ocr(path)
        if ext in (".txt", ".md", ".csv"):
            with open(path, encoding="utf-8", errors="replace") as fh:
                return fh.read()
    except Exception:
        return ""
    return ""


def _pdf_text(path):
    for mod in ("pypdf", "PyPDF2"):
        try:
            m = __import__(mod)
            if hasattr(m, "PdfReader"):
                reader = m.PdfReader(path)
                return "\n".join((p.extract_text() or "") for p in reader.pages)
            reader = m.PdfFileReader(path)
            return "\n".join((p.extract_text() or "") for p in reader.pages)
        except Exception:
            pass
    with open(path, "rb") as fh:
        raw = fh.read()
    out = []
    for match in re.findall(rb"\((?:[^()\\]|\\.)*\)\s*Tj", raw):
        s = match[1:match.rfind(b")")].decode("latin-1", "replace")
        s = s.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
        out.append(s)
    return "\n".join(out)


def _image_ocr(path):
    try:
        import pytesseract
        from PIL import Image

        return pytesseract.image_to_string(Image.open(path))
    except Exception:
        return ""


def _money(raw):
    cleaned = re.sub(r"[^\d.,-]", "", raw).replace(",", ".")
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None


def _norm_date(raw):
    m = re.match(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})", raw.strip())
    if not m:
        return ""
    d, mo, y = m.groups()
    if len(y) == 2:
        y = "20" + y
    return "%s-%s-%s" % (y, mo.zfill(2), d.zfill(2))


def parse_invoice(text):
    fields = {"numero": "", "date": "", "echeance": "", "fournisseur": "", "ht": None, "tva": None, "ttc": None, "tva_rate": None}
    if not text:
        return fields
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    m = re.search(r"(?:facture|invoice)\s*(?:n[°o.]?|num(?:éro)?|#)?\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9\-/]{2,})", text, re.I)
    if m:
        fields["numero"] = m.group(1).upper()
    m = re.search(r"date\s*[:\-]?\s*(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4})", text, re.I)
    if m:
        fields["date"] = _norm_date(m.group(1))
    if not fields["date"]:
        m = re.search(r"(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4})", text)
        if m:
            fields["date"] = _norm_date(m.group(1))
    m = re.search(r"[ée]ch[ée]ance\s*[:\-]?\s*(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4})", text, re.I)
    if m:
        fields["echeance"] = _norm_date(m.group(1))
    m = re.search(r"fournisseur\s*[:\-]\s*(.+)", text, re.I)
    if m:
        fields["fournisseur"] = m.group(1).strip()
    elif lines:
        fields["fournisseur"] = lines[0][:80]
    m = re.search(r"TVA\s*\(?\s*(\d+(?:[.,]\d+)?)\s*%", text, re.I)
    if m:
        fields["tva_rate"] = m.group(1).replace(",", ".")
    m = re.search(r"(?:montant\s+)?HT\s*[:\-]?\s*([\d\s\u00a0.,]+)", text, re.I)
    if m:
        fields["ht"] = _money(m.group(1))
    m = re.search(r"TVA\s*(?:\(?\s*\d+(?:[.,]\d+)?\s*%\)?)?\s*[:\-]?\s*([\d\s\u00a0.,]+)", text, re.I)
    if m:
        fields["tva"] = _money(m.group(1))
    m = re.search(r"(?:total\s+)?TTC\s*[:\-]?\s*([\d\s\u00a0.,]+)", text, re.I)
    if m:
        fields["ttc"] = _money(m.group(1))
    elif fields["ht"] is not None and fields["tva"] is not None:
        fields["ttc"] = round(fields["ht"] + fields["tva"], 2)
    return fields


def _pdf_escape(line):
    return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").replace("—", "-").replace("°", " deg ")


def make_demo_invoice_pdf(path):
    lines = [l for l in INVOICE_SAMPLE_TEXT.splitlines() if l.strip()]
    content = "BT /F1 11 Tf 50 780 Td 16 TL\n" + "".join("(%s) Tj T*\n" % _pdf_escape(l) for l in lines) + "ET"
    stream = content.encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += ("%d 0 obj\n" % i).encode() + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += ("xref\n0 %d\n" % (len(objects) + 1)).encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += ("%010d 00000 n \n" % off).encode()
    out += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref_pos)).encode()
    with open(path, "wb") as fh:
        fh.write(bytes(out))
