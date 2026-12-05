"""Sweep chart as plain SVG text. Fixed 640 x 400 box, no timestamps."""
from xml.sax.saxutils import escape

W, H = 640, 400
LEFT, RIGHT, TOP, BOTTOM = 60, 20, 30, 50


def _f(v):
    return f"{v:.2f}"


def sweep_chart(points, title):
    """points: list of (label, avg_on_hand, fill_rate, csl or None)."""
    xs = [p[1] for p in points]
    lo, hi = min(xs), max(xs)
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    ys = [p[2] for p in points] + [p[3] for p in points if p[3] is not None]
    y_lo = int(min(ys) * 10) / 10
    if y_lo >= 1:
        y_lo = 0.9
    pw, ph = W - LEFT - RIGHT, H - TOP - BOTTOM

    def px(x):
        return LEFT + (x - lo) / (hi - lo) * pw

    def py(y):
        return TOP + (1 - (y - y_lo) / (1 - y_lo)) * ph

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"'
           ' font-family="sans-serif" font-size="11">',
           f'<rect x="0" y="0" width="{W}" height="{H}" fill="white"/>',
           f'<text x="{_f(LEFT)}" y="18" font-size="13">{escape(title)}</text>',
           f'<line x1="{_f(LEFT)}" y1="{_f(TOP)}" x2="{_f(LEFT)}" y2="{_f(TOP + ph)}" stroke="black"/>',
           f'<line x1="{_f(LEFT)}" y1="{_f(TOP + ph)}" x2="{_f(LEFT + pw)}" y2="{_f(TOP + ph)}" '
           'stroke="black"/>',
           f'<text x="{_f(LEFT + pw / 2)}" y="{H - 10}" text-anchor="middle">'
           'average on-hand (units)</text>',
           f'<text x="14" y="{_f(TOP + ph / 2)}" text-anchor="middle" '
           f'transform="rotate(-90 14 {_f(TOP + ph / 2)})">service (0 to 1)</text>']
    for i in range(5):
        y = y_lo + (1 - y_lo) * i / 4
        out.append(f'<text x="{LEFT - 6}" y="{_f(py(y) + 4)}" text-anchor="end">{y:.2f}</text>')
        x = lo + (hi - lo) * i / 4
        out.append(f'<text x="{_f(px(x))}" y="{_f(TOP + ph + 16)}" text-anchor="middle">{x:.0f}</text>')
    series = (("fill_rate", 2, "#1f77b4", "circle"), ("csl", 3, "#d62728", "square"))
    for name, idx, color, shape in series:
        pts = [(px(p[1]), py(p[idx])) for p in points if p[idx] is not None]
        out.append(f'<polyline fill="none" stroke="{color}" points="'
                   + " ".join(f"{_f(x)},{_f(y)}" for x, y in pts) + '"/>')
        for p in points:
            if p[idx] is None:
                continue
            x, y = px(p[1]), py(p[idx])
            if shape == "circle":
                out.append(f'<circle class="pt" data-series="{name}" cx="{_f(x)}" cy="{_f(y)}" '
                           f'r="4" fill="{color}"/>')
            else:
                out.append(f'<rect class="pt" data-series="{name}" x="{_f(x - 4)}" y="{_f(y - 4)}" '
                           f'width="8" height="8" fill="{color}"/>')
            if name == "fill_rate":
                out.append(f'<text x="{_f(x)}" y="{_f(y - 8)}" text-anchor="middle">'
                           f'{escape(str(p[0]))}</text>')
    out.append(f'<circle cx="{_f(W - 150)}" cy="14" r="4" fill="#1f77b4"/>'
               f'<text x="{_f(W - 142)}" y="18">fill rate</text>'
               f'<rect x="{_f(W - 86)}" y="10" width="8" height="8" fill="#d62728"/>'
               f'<text x="{_f(W - 74)}" y="18">csl</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"
