"""Build the profile's SVG assets (light and dark variants).

Text is converted to vector outlines so the SVGs render identically on every
platform without web fonts. Typefaces: KaTeX Main / Typewriter (SIL OFL 1.1,
https://github.com/KaTeX/KaTeX/tree/main/fonts). Place the .ttf files in
tools/fonts/ (not committed) and run:  python3 tools/build_assets.py
Requires fontTools.
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
OUT = ROOT / "assets"

THEMES = {
    "light": dict(ink="#1F2328", muted="#59636E", faint="#D1D9E0", hair="#E6EAEF",
                  red="#B4332B", teal="#1A7F74"),
    "dark": dict(ink="#E6EDF3", muted="#9198A1", faint="#3D444D", hair="#262C34",
                 red="#F47067", teal="#4FC3B4"),
}


class Face:
    def __init__(self, name):
        self.f = TTFont(FONTS / f"KaTeX_{name}.ttf")
        self.cmap = self.f.getBestCmap()
        self.gs = self.f.getGlyphSet()
        self.hmtx = self.f["hmtx"]
        self.upm = self.f["head"].unitsPerEm


F = {k: Face(v) for k, v in dict(rm="Main-Regular", it="Main-Italic", bf="Main-Bold",
                                     tt="Typewriter-Regular").items()}
FALLBACK = [F["rm"]]
DEFS = {}


def _glyph(face, ch):
    for fc in [face] + FALLBACK:
        if ord(ch) in fc.cmap:
            return fc, fc.cmap[ord(ch)]
    return None, None


def measure(s, face, size, ls=0.0):
    w = 0.0
    for ch in s:
        if ch == "·":
            w += 0.42 * size + ls
            continue
        fc, g = _glyph(face, ch)
        w += (fc.hmtx[g][0] / fc.upm * size if g else 0.3 * size) + ls
    return w - ls if s else 0.0


def text(s, face, size, x, y, fill, ls=0.0, anchor="start", opacity=None):
    """Return an SVG <path> for string s with baseline at y."""
    face = F[face]
    w = measure(s, face, size, ls)
    cx = x - (w if anchor == "end" else w / 2 if anchor == "middle" else 0)
    d, dots = [], []
    for ch in s:
        if ch == "·":
            r = 0.055 * size
            dots.append(f'<circle cx="{cx + 0.21 * size:.2f}" cy="{y - 0.25 * size:.2f}" r="{r:.2f}"/>')
            cx += 0.42 * size + ls
            continue
        fc, g = _glyph(face, ch)
        if g is None:
            cx += 0.3 * size + ls
            continue
        sc = size / fc.upm
        key = (id(fc), g)
        if key not in DEFS:
            pen = SVGPathPen(fc.gs, ntos=lambda v: str(round(v)))
            fc.gs[g].draw(pen)
            DEFS[key] = (f"g{len(DEFS)}", pen.getCommands())
        gid = DEFS[key][0]
        if DEFS[key][1]:
            d.append(f'<use href="#{gid}" transform="translate({cx:.1f} {y:.1f}) scale({sc:.4g} {-sc:.4g})"/>')
        cx += fc.hmtx[g][0] * sc + ls
    op = f' opacity="{opacity}"' if opacity is not None else ""
    out = f'<g fill="{fill}"{op}>{"".join(d)}{"".join(dots)}</g>'
    return out, w


def T(*a, **k):
    return text(*a, **k)[0]


def wrap(s, face, size, width):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if measure(t, F[face], size) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def svg(w, h, body, title):
    defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in DEFS.values() if d)
    DEFS.clear()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w - 120}" height="{h}" '
            f'viewBox="60 0 {w - 120} {h}" role="img" aria-label="{title}"><title>{title}</title>'
            f'<defs>{defs}</defs>{body}</svg>\n')


def line(x1, y1, x2, y2, c, sw=1.0, extra=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}"{extra}/>'


def double_rule(x1, x2, y, c, sw=1.4, gap=4):
    return line(x1, y, x2, y, c, sw) + line(x1, y + gap, x2, y + gap, c, sw)


# ----------------------------------------------------------------- hero
def hero(c):
    W, H = 1200, 430
    b = []
    b.append(T("ACCOUNTING · STATISTICS · COMPUTATION", "tt", 18, 60, 50, c["muted"], ls=2.2))
    b.append(line(60, 70, 1140, 70, c["faint"]))
    b.append(T("Xinyi Hu", "rm", 124, 54, 222, c["ink"]))
    b.append(T("On disclosure, information, and inference.", "it", 33, 62, 282, c["muted"]))
    b.append(f'<rect x="62" y="306" width="46" height="3" fill="{c["red"]}"/>')

    # Decorative motif: an abstract page of text (lines = sentences) with a few
    # highlighted spans, closed by a ledger double rule. Not data.
    x0, top, rows = 790, 100, 15
    import random
    rnd = random.Random(630)
    for i in range(rows):
        y = top + i * 14
        full = 330
        ln = full if i % 5 != 4 else rnd.randint(120, 230)
        b.append(f'<rect x="{x0}" y="{y}" width="{ln}" height="2.4" rx="1.2" fill="{c["faint"]}"/>')
        if i in (2, 6, 7, 11):
            s = rnd.randint(20, ln - 90)
            L = rnd.randint(40, 85)
            b.append(f'<rect x="{x0 + s}" y="{y - 0.8}" width="{L}" height="4" rx="2" fill="{c["red"] if i != 11 else c["teal"]}"/>')
    yb = top + rows * 14 + 6
    b.append(double_rule(x0 + 230, x0 + 330, yb, c["ink"], 1.3, 4))

    b.append(double_rule(60, 1140, 352, c["ink"], 1.4, 4.5))
    b.append(T("APPLIED STATISTICS · UNIVERSITY OF MICHIGAN", "tt", 17, 60, 397, c["ink"], ls=1.6))
    b.append(T("FINANCIAL MANAGEMENT · NANJING UNIVERSITY", "tt", 17, 1140, 397, c["muted"], ls=1.6, anchor="end"))
    return svg(W, H, "".join(b), "Xinyi Hu. Accounting, statistics, computation. On disclosure, information, and inference.")


# ----------------------------------------------------------------- note header
def note_header(c, num, title, W=1200, H=96):
    b = []
    b.append(T(f"NOTE {num}", "tt", 17, 60, 40, c["red"], ls=2.4))
    t, w = text(title, "rm", 40, 60, 82, c["ink"])
    b.append(t)
    b.append(line(60 + w + 24, 70, 1140, 70, c["faint"]))
    return b


def focus(c):
    W, H = 1200, 400
    b = note_header(c, 1, "Research focus")
    cols = [
        ("I.  QUESTIONS", ["Disclosure and information", "environments", "AI and accounting", "Regulation and taxation"], [0, 0, 1, 2]),
        ("II.  METHODS", ["Empirical research", "and econometrics", "Causal inference", "Statistical modeling",
                          "Machine learning and NLP"], [0, 0, 1, 2, 3]),
        ("III.  TOOLS", ["Python", "R", "Stata", "SQL"], [0, 1, 2, 3]),
    ]
    xs = [60, 440, 820]
    for (head, items, grp), x in zip(cols, xs):
        b.append(T(head, "tt", 17, x, 134, c["muted"], ls=2.0))
        y = 176
        prev = None
        for it, g in zip(items, grp):
            if prev is not None and g != prev:
                y += 12
            b.append(T(it, "rm", 26, x, y, c["ink"]))
            y += 34
            prev = g
    for x in (410, 790):
        b.append(line(x, 116, x, 352, c["faint"]))
    b.append(line(60, 378, 1140, 378, c["faint"]))
    return svg(W, H, "".join(b), "Note 1, research focus. Questions: disclosure and information environments; AI and accounting; regulation and taxation. Methods: empirical research and econometrics; causal inference; statistical modeling; machine learning and NLP. Tools: Python, R, Stata, SQL.")


def selected_header(c):
    b = note_header(c, 2, "Selected research")
    return svg(1200, 96, "".join(b), "Note 2, selected research")


# ----------------------------------------------------------------- project cards
def card_frame(c, accent, H, tag, title1, title2, desc, stats, url):
    b = []
    b.append(f'<rect x="60.5" y="8.5" width="1079" height="{H - 17}" rx="3" fill="none" stroke="{c["faint"]}"/>')
    b.append(f'<rect x="60" y="8" width="5" height="{H - 16}" fill="{accent}"/>')
    b.append(T(tag, "tt", 16, 100, 58, accent, ls=2.0))
    b.append(T(title1, "rm", 35, 98, 110, c["ink"]))
    b.append(T(title2, "it", 35, 98, 152, c["ink"]))
    y = 204
    for ln in wrap(desc, "rm", 21, 480):
        b.append(T(ln, "rm", 21, 100, y, c["muted"]))
        y += 31
    # stats: two rows x two columns
    sy = y + 30
    for i, (num, lab) in enumerate(stats):
        x = 100 + (i % 2) * 245
        yy = sy + (i // 2) * 88
        b.append(T(num, "rm", 34, x, yy, c["ink"]))
        b.append(T(lab, "tt", 15, x, yy + 26, c["muted"], ls=1.0))
    b.append(T(url, "tt", 17, 100, H - 38, accent, ls=0.6))
    return b


def card_10k(c):
    H = 650
    acc = c["red"]
    b = card_frame(c, acc, H, "PYTHON · FINANCIAL TEXT · NLP · MACHINE LEARNING",
                   "NLP Analysis of 10-K Disclosures", "and Market Reactions",
                   "Do annual reports carry information about short-term stock return direction? "
                   "A document-level pipeline over roughly 55,000 U.S. 10-K filings compares TF-IDF, "
                   "Word2Vec, FinBERT embeddings and hierarchical attention on very long documents.",
                   [("≈ 55,000", "10-K FILINGS, 1994–2021"), ("1.83 B", "WORD TOKENS, TRAINING SPLIT"),
                    ("0.554", "TEST MACRO-F1, TF-IDF"), ("0.363", "MAJORITY-CLASS BENCHMARK")],
                   "github.com/xinyihu-gif/10-k-disclosure-nlp  →")
    # chart: selected TF-IDF logistic-regression coefficients (project results)
    feats = [("dividends", -1.103), ("earnings", -1.066), ("contracts", -1.001), ("credit facility", -0.970),
             ("repurchase", -0.956), ("revenue", -0.568), ("operating expenses", 0.561), ("risks", 0.664),
             ("loss", 0.757), ("going concern", 0.773), ("decrease", 0.893), ("net loss", 1.048)]
    px0, px1, zx = 640, 1100, 900          # label column ends near 880
    zx = 905
    sc = 175 / 1.2
    b.append(T("SELECTED TF-IDF COEFFICIENTS", "tt", 15, 640, 58, c["muted"], ls=1.6))
    top = 98
    step = 31
    b.append(line(zx, top - 18, zx, top + step * 11 + 14, c["muted"], 1))
    for v in (-1.0, -0.5, 0.5, 1.0):
        x = zx + v * sc
        b.append(line(x, top - 14, x, top + step * 11 + 10, c["hair"], 1, ' stroke-dasharray="2 4"'))
    for i, (name, v) in enumerate(feats):
        y = top + i * step
        x = zx + v * sc
        col = c["ink"] if v < 0 else acc
        b.append(line(zx, y, x, y, col, 2))
        b.append(f'<circle cx="{x:.1f}" cy="{y}" r="5" fill="{col}"/>')
        if v < 0:
            b.append(T(name, "rm", 19, x - 12, y + 5.5, c["ink"], anchor="end"))
        else:
            b.append(T(name, "rm", 19, zx - 12, y + 5.5, c["ink"], anchor="end"))
    ya = top + step * 11 + 40
    for v in (-1.0, 0.0, 1.0):
        b.append(T(f"{v:+.1f}".replace("+0.0", "0").replace("-", "−"), "tt", 15, zx + v * sc, ya, c["muted"], anchor="middle"))
    b.append(T("←  favors positive return", "it", 18, zx - 10, ya + 28, c["muted"], anchor="end"))
    b.append(T("favors zero / negative  →", "it", 18, zx + 10, ya + 28, acc))
    cap = "Illustrative terms from the fitted TF-IDF logistic regression (project results); not the top-ranked features."
    for k, ln in enumerate(wrap(cap, "rm", 16, 490)):
        b.append(T(ln, "rm", 16, 640, ya + 64 + k * 22, c["muted"]))
    return svg(1200, H, "".join(b), "Project: NLP Analysis of 10-K Disclosures and Market Reactions. About 55,000 U.S. 10-K filings; TF-IDF test macro-F1 0.554 versus 0.363 for the majority-class benchmark. Chart of selected TF-IDF logistic-regression coefficients.")


HOURLY = [6.0774531130274, 6.10380257922325, 6.21543027955404, 6.11137740484648, 6.05822169551458,
          5.84959040076671, 5.68974003347878, 5.72396156365625, 5.81182696621682, 5.92401523674293,
          6.04905804183715, 6.1029618606623, 6.13273068170976, 6.18669401195195, 6.20493301511314,
          6.20325634613594, 6.17853753827998, 6.15599972867298, 6.14468478442294, 6.14565717464732,
          6.15212023258342, 6.1482811500843, 6.13250304094139, 6.10132447725608]


def card_austin(c):
    H = 650
    acc = c["teal"]
    b = card_frame(c, acc, H, "R · LARGE-SCALE DATA · REGRESSION · INFERENCE",
                   "Statistical Analysis of Shared", "Micromobility Trip Patterns",
                   "How does trip duration depend on distance, timing and vehicle type? Regression analysis of "
                   "about 3.49 million e-scooter and bicycle trips in Austin, Texas, with robust inference, GLS, "
                   "interaction models and exploratory breakpoint analysis.",
                   [("3.49 M", "TRIPS, AUSTIN, 2021"), ("0.478 → 0.536", "R-SQUARED, LINEAR → QUADRATIC"),
                    ("HC3 · GLS", "ROBUST SE, VARIANCE MODEL"), ("2.7 km", "SCOOTER–BICYCLE GAP CLOSES")],
                   "github.com/xinyihu-gif/austin-micromobility-analysis  →")
    b.append(T("MEAN LOG TRIP DURATION BY LOCAL HOUR", "tt", 15, 640, 58, c["muted"], ls=1.6))
    x0, x1, y0, y1 = 660, 1100, 110, 400   # y0 top, y1 bottom
    lo, hi = 5.6, 6.3
    X = lambda h: x0 + (x1 - x0) * h / 23
    Y = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
    for v in (5.7, 5.9, 6.1, 6.3):
        b.append(line(x0, Y(v), x1, Y(v), c["hair"], 1, ' stroke-dasharray="2 4"'))
        b.append(T(f"{v:.1f}", "tt", 15, x0 - 10, Y(v) + 4, c["muted"], anchor="end"))
    b.append(line(x0, y1 + 14, x1, y1 + 14, c["muted"], 1))
    pts = " ".join(f"{X(h):.1f},{Y(v):.1f}" for h, v in enumerate(HOURLY))
    area = f"{X(0):.1f},{y1 + 14} " + pts + f" {X(23):.1f},{y1 + 14}"
    b.append(f'<polygon points="{area}" fill="{acc}" opacity="0.10"/>')
    b.append(f'<polyline points="{pts}" fill="none" stroke="{acc}" stroke-width="2.4" stroke-linejoin="round"/>')
    for h, v in enumerate(HOURLY):
        b.append(f'<circle cx="{X(h):.1f}" cy="{Y(v):.1f}" r="3.2" fill="{acc}"/>')
    for h, lab in ((0, "0h"), (6, "6h"), (12, "12h"), (18, "18h"), (23, "23h")):
        b.append(line(X(h), y1 + 14, X(h), y1 + 20, c["muted"], 1))
        b.append(T(lab, "tt", 15, X(h), y1 + 38, c["muted"], anchor="middle"))
    # annotate the early-morning minimum (hour 6)
    b.append(T("shortest trips, 6–7 AM", "it", 18, X(6) + 14, Y(HOURLY[6]) + 5, c["ink"]))
    cap = "Hourly means from the project's exploratory intraday analysis (24 points, Austin local time)."
    for k, ln in enumerate(wrap(cap, "rm", 16, 490)):
        b.append(T(ln, "rm", 16, 640, 486 + k * 22, c["muted"]))
    return svg(1200, H, "".join(b), "Project: Statistical Analysis of Shared Micromobility Trip Patterns. About 3.49 million trips in Austin, Texas, 2021, analyzed in R. Chart of mean log trip duration by local hour.")


def footer(c):
    b = [double_rule(60, 1140, 20, c["ink"], 1.4, 4.5)]
    b.append(T("XINYI HU", "tt", 16, 60, 64, c["muted"], ls=2.4))
    b.append(T("ACCOUNTING · STATISTICS · COMPUTATION", "tt", 16, 1140, 64, c["muted"], ls=2.4, anchor="end"))
    return svg(1200, 80, "".join(b), "End of notes")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for mode, c in THEMES.items():
        for name, fn in (("hero", hero), ("focus", focus), ("selected", selected_header),
                         ("project-10k", card_10k), ("project-austin", card_austin), ("footer", footer)):
            (OUT / f"{name}-{mode}.svg").write_text(fn(c))
    print("ok")
