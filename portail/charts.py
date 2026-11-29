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
