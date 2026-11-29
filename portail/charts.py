import html
import math

INK = "#14171c"
ACCENT = "#c9f24b"
GREEN = "#177a4c"
BLUE = "#1d4ed8"
AMBER = "#b97a0a"
RED = "#b42318"
MUTED = "#8a857a"


def _esc(value):
    return html.escape("" if value is None else str(value))


def _short(label, n=14):
    label = str(label)
    return label if len(label) <= n else label[: n - 1] + "…"


def bar_chart(items, width=560, height=240, color=INK, unit=""):
    if not items:
        return ""
    values = [v for _, v in items]
    maxv = max(values + [1])
    top = 28
    bottom = 46
    left = 8
    plot_h = height - top - bottom
    plot_w = width - left - 8
    n = len(items)
    slot = plot_w / n
    bar_w = max(6, slot * 0.62)
    parts = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" xmlns="http://www.w3.org/2000/svg">' % (width, height)]
    parts.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#e8e4d9" stroke-width="1"/>' % (left, top + plot_h, width - 8, top + plot_h))
    for i, (label, value) in enumerate(items):
        h = plot_h * (value / maxv) if maxv else 0
        x = left + i * slot + (slot - bar_w) / 2
        y = top + plot_h - h
        parts.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="%s"/>' % (x, y, bar_w, max(h, 1), color))
        parts.append('<text x="%.1f" y="%d" font-size="10" text-anchor="middle" fill="%s">%s%s</text>' % (x + bar_w / 2, int(y) - 5, INK, _esc(_fmt(value)), _esc(unit)))
        parts.append('<text x="%.1f" y="%d" font-size="10" text-anchor="middle" fill="%s">%s</text>' % (x + bar_w / 2, top + plot_h + 16, MUTED, _esc(_short(label))))
    parts.append("</svg>")
    return "".join(parts)


def donut_chart(parts_data, size=190):
    total = sum(v for _, v, _ in parts_data) or 1
    r = 62
    c = 2 * math.pi * r
    cx = size / 2
    parts = ['<svg viewBox="0 0 %d %d" width="%d" role="img" xmlns="http://www.w3.org/2000/svg">' % (size, size, size)]
    offset = 0.0
    for label, value, color in parts_data:
        frac = value / total
        dash = frac * c
        parts.append('<circle cx="%.1f" cy="%.1f" r="%d" fill="none" stroke="%s" stroke-width="22" stroke-dasharray="%.2f %.2f" stroke-dashoffset="%.2f" transform="rotate(-90 %.1f %.1f)"/>' % (cx, cx, r, color, dash, c - dash, -offset * c, cx, cx))
        offset += frac
    parts.append('<text x="%.1f" y="%.1f" font-size="16" font-weight="700" text-anchor="middle" fill="%s">%d</text>' % (cx, cx - 4, INK, int(total)))
    parts.append('<text x="%.1f" y="%.1f" font-size="10" text-anchor="middle" fill="%s">tâches</text>' % (cx, cx + 14, MUTED))
    parts.append("</svg>")
    return "".join(parts)


def line_chart(series, labels, width=560, height=220):
    all_values = [v for _, values, _ in series for v in values]
    maxv = max(all_values + [1])
    minv = min([0] + all_values)
    top, bottom, left = 24, 30, 8
    plot_w = width - left - 10
    plot_h = height - top - bottom
    n = max(len(labels), 1)

    def x_at(i):
        return left + (plot_w * i / max(n - 1, 1))

    def y_at(v):
        return top + plot_h * (1 - (v - minv) / (maxv - minv or 1))

    parts = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" xmlns="http://www.w3.org/2000/svg">' % (width, height)]
    for i in range(4):
        gy = top + plot_h * i / 3
        parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eee9dd" stroke-width="1"/>' % (left, gy, width - 10, gy))
    for si, (name, values, color) in enumerate(series):
        pts = " ".join("%.1f,%.1f" % (x_at(i), y_at(v)) for i, v in enumerate(values))
        parts.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>' % (pts, color))
        for i, v in enumerate(values):
            parts.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="%s"/>' % (x_at(i), y_at(v), color))
    for i, label in enumerate(labels):
        parts.append('<text x="%.1f" y="%d" font-size="10" text-anchor="middle" fill="%s">%s</text>' % (x_at(i), height - 8, MUTED, _esc(label)))
    parts.append("</svg>")
    return "".join(parts)


def progress_bar(pct):
    pct = max(0, min(100, int(pct)))
    color = GREEN if pct >= 75 else (AMBER if pct >= 40 else RED)
    return '<div class="progress"><div style="width:%d%%;background:%s"></div></div>' % (pct, color)


def _fmt(v):
    if abs(v) >= 1000000:
        return "%.1fM" % (v / 1000000)
    if abs(v) >= 1000:
        return "%.0fk" % (v / 1000)
    return "%g" % v


GANTT_STATUT_COLORS = {"en cours": BLUE, "terminée": GREEN, "en pause": AMBER, "préparation": MUTED}
GANTT_TASK_COLORS = {"Terminé": GREEN, "En cours": BLUE, "À faire": AMBER}


def gantt_chart(missions, month, today):
    import calendar as _cal
    from datetime import date as _date

    y, m = int(month[:4]), int(month[5:7])
    ndays = _cal.monthrange(y, m)[1]
    month_start = _date(y, m, 1)
    month_end = _date(y, m, ndays)

    def to_date(s):
        try:
            return _date(int(str(s)[:4]), int(str(s)[5:7]), int(str(s)[8:10]))
        except (ValueError, TypeError, IndexError):
            return None

    label_w = 230
    chart_w = 730
    row_h = 42
    head_h = 34
    rows = list(missions)
    h = head_h + row_h * max(len(rows), 1) + 16
    W = 1000
    span = max(ndays - 1, 1)

    def x_of(d):
        dd = to_date(d)
        if dd is None:
            return None
        dd = min(max(dd, month_start), month_end)
        return label_w + (dd - month_start).days / span * chart_w

    p = [f'<svg viewBox="0 0 {W} {h}" width="100%" role="img" aria-label="Planning Gantt {_esc(month)}">']
    for day in range(1, ndays + 1):
        x = label_w + (day - 1) / span * chart_w
        p.append(f'<line x1="{x:.1f}" y1="{head_h}" x2="{x:.1f}" y2="{h - 8}" stroke="#e8e4d9" stroke-width="1"/>')
        if day % 2 == 1 or ndays <= 15:
            p.append(f'<text x="{x + chart_w / span / 2:.1f}" y="14" font-size="9" fill="#6f6a5e" text-anchor="middle">{day}</text>')
    p.append(f'<line x1="{label_w}" y1="{head_h}" x2="{W - 8}" y2="{head_h}" stroke="#14171c" stroke-width="1.5"/>')
    yy = head_h + 8
    for row in rows:
        title = _esc(_short(row["title"], 24))
        p.append(f'<text x="4" y="{yy + 15}" font-size="11" font-weight="600" fill="#14171c">{title}</text>')
        d0 = to_date(row.get("date_debut")) or month_start
        d1 = to_date(row.get("date_fin")) or d0
        x0 = label_w + (min(max(d0, month_start), month_end) - month_start).days / span * chart_w
        x1 = label_w + (min(max(d1, month_end), month_end) - month_start).days / span * chart_w
        x1 = max(x1, x0 + 8)
        color = GANTT_STATUT_COLORS.get(row.get("statut"), MUTED)
        pct = row.get("pct") or 0
        p.append(f'<rect x="{x0:.1f}" y="{yy + 4}" width="{x1 - x0:.1f}" height="16" rx="8" fill="{color}" fill-opacity="0.22"/>')
        p.append(f'<rect x="{x0:.1f}" y="{yy + 4}" width="{(x1 - x0) * pct / 100.0:.1f}" height="16" rx="8" fill="{color}"/>')
        p.append(f'<rect x="{x0:.1f}" y="{yy + 4}" width="{x1 - x0:.1f}" height="16" rx="8" fill="none" stroke="{color}" stroke-width="1.5"/>')
        for t in row.get("tasks") or []:
            x = x_of(t.get("due_date"))
            if x is None:
                continue
            tc = GANTT_TASK_COLORS.get(t.get("status"), AMBER)
            p.append(f'<rect x="{x - 4:.1f}" y="{yy + 24}" width="8" height="8" rx="1.5" fill="{tc}" transform="rotate(45 {x:.1f} {yy + 28})"><title>{_esc(t.get("title", ""))} ({_esc(t.get("due_date") or "")})</title></rect>')
        p.append(f'<line x1="0" y1="{yy + row_h - 6}" x2="{W - 8}" y2="{yy + row_h - 6}" stroke="#f0ede4" stroke-width="1"/>')
        yy += row_h
    if not rows:
        p.append(f'<text x="{label_w}" y="{head_h + 24}" font-size="12" fill="#6f6a5e">Aucune mission ce mois-ci — ajoutez-en une dans l\'onglet Missions.</text>')
    td = to_date(today)
    if td and month_start <= td <= month_end:
        x = label_w + (td - month_start).days / span * chart_w
        p.append(f'<line x1="{x:.1f}" y1="{head_h}" x2="{x:.1f}" y2="{h - 8}" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>')
        p.append(f'<text x="{x:.1f}" y="{head_h - 6}" font-size="9" font-weight="700" fill="{RED}" text-anchor="middle">AUJOURD\'HUI</text>')
    p.append("</svg>")
    return "".join(p)
