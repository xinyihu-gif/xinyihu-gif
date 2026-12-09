"""Build the profile's SVG assets (light and dark variants).

Text is converted to vector outlines so the SVGs render identically on every
platform without web fonts. Typefaces (place the .ttf files in tools/fonts/,
which is not committed):
  - Ubuntu Light / Ubuntu Mono (Ubuntu Font Licence 1.0)
  - KaTeX Main, used only as a fallback for arrows (SIL OFL 1.1)
Run:  python3 tools/build_assets.py      (requires fontTools)

Chart values are copied from the project repositories' reported results.
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
OUT = ROOT / "assets"
W = 1080  # every asset shares this width

THEMES = {
    # panel = hero background; the hero is a dark panel in both themes
    "light": dict(panel="#0F1726", panel_line="#0F1726", on_panel="#F2EDE3", on_panel_mute="#97A0AE",
                  grid="#FFFFFF", ink="#141A24", muted="#5A6372", faint="#D8DDE3", hair="#E9ECF0",
                  gold="#A8792A", gold_hi="#D8B26A", teal="#17776F", neg="#141A24", blue="#3E5C9A", blue_soft="#9FB0D3",
                  rust="#A4503C", bg="#FFFFFF"),
    "dark": dict(panel="#111A29", panel_line="#25314A", on_panel="#F2EDE3", on_panel_mute="#97A0AE",
                 grid="#FFFFFF", ink="#E8E5DF", muted="#9AA1AC", faint="#30363D", hair="#21262D",
                 gold="#D9B56E", gold_hi="#D9B56E", teal="#5CC2B5", neg="#C9CED6", blue="#8EA9E8", blue_soft="#4A5A7E",
                 rust="#D98E76", bg="#0D1117"),
}


class Face:
    def __init__(self, fname):
        self.f = TTFont(FONTS / fname)
        self.cmap = self.f.getBestCmap()
        self.gs = self.f.getGlyphSet()
        self.hmtx = self.f["hmtx"]
        self.upm = self.f["head"].unitsPerEm
        self.kern = {}
        if "kern" in self.f:
            for t in self.f["kern"].kernTables:
                self.kern.update(getattr(t, "kernTable", {}))


F = {"lt": Face("Ubuntu-L.ttf"), "mono": Face("UbuntuMono-R.ttf")}
FALLBACK = [Face("KaTeX_Main-Regular.ttf")]
DEFS = {}


def _glyph(face, ch):
    for fc in [face] + FALLBACK:
        if ord(ch) in fc.cmap:
            return fc, fc.cmap[ord(ch)]
    return None, None


def _layout(s, face, size, ls):
    out, x, prev = [], 0.0, None
    for ch in s:
        fc, g = _glyph(face, ch)
        if g is None:
            x += 0.3 * size + ls
            prev = None
            continue
        sc = size / fc.upm
        if prev and prev[0] is fc:
            x += fc.kern.get((prev[1], g), 0) * sc
        out.append((fc, g, x))
        x += fc.hmtx[g][0] * sc + ls
        prev = (fc, g)
    return out, (x - ls if s else 0.0)


def measure(s, face, size, ls=0.0):
    return _layout(s, F[face], size, ls)[1]


def text(s, face, size, x, y, fill, ls=0.0, anchor="start"):
    """SVG group of <use> glyph references for string s, baseline at y."""
    glyphs, w = _layout(s, F[face], size, ls)
    x0 = x - (w if anchor == "end" else w / 2 if anchor == "middle" else 0)
    uses = []
    for fc, g, dx in glyphs:
        key = (id(fc), g)
        if key not in DEFS:
            pen = SVGPathPen(fc.gs, ntos=lambda v: str(round(v)))
            fc.gs[g].draw(pen)
            DEFS[key] = (f"g{len(DEFS)}", pen.getCommands())
        gid, d = DEFS[key]
        if d:
            sc = size / fc.upm
            uses.append(f'<use href="#{gid}" transform="translate({x0 + dx:.1f} {y:.1f}) scale({sc:.4g} {-sc:.4g})"/>')
    return f'<g fill="{fill}">{"".join(uses)}</g>', w


def T(*a, **k):
    return text(*a, **k)[0]


def svg(h, body, title):
    defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in DEFS.values() if d)
    DEFS.clear()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
            f'role="img" aria-label="{title}"><title>{title}</title><defs>{defs}</defs>{body}</svg>\n')


def line(x1, y1, x2, y2, c, sw=1.0, extra=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}"{extra}/>'


def double_rule(x1, x2, y, c, sw=1.4, gap=4.5):
    return line(x1, y, x2, y, c, sw) + line(x1, y + gap, x2, y + gap, c, sw)


# ------------------------------------------------------------------ hero
def hero(c):
    """Name above a T-account; the two degrees sit in the account's two columns."""
    H = 500
    b = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{c["panel"]}" stroke="{c["panel_line"]}"/>']
    for x in range(90, W, 90):  # faint ledger-paper column rules
        b.append(line(x, 1, x, H - 1, c["grid"], 1, ' opacity="0.035"'))
    b.append(T("Xinyi Hu", "lt", 132, 60, 196, c["on_panel"], ls=-2))
    b.append(f'<rect x="68" y="232" width="56" height="4" fill="{c["gold_hi"]}"/>')
    ty, mid = 290, W / 2
    b.append(line(64, ty, W - 64, ty, c["on_panel"], 2.2))
    b.append(line(mid, ty, mid, 452, c["on_panel"], 2.2))
    for x0, lab, deg, uni in ((64, "MASTER'S STUDENT", "Applied Statistics", "University of Michigan"),
                              (mid + 36, "UNDERGRADUATE", "Financial Management", "Nanjing University")):
        b.append(T(lab, "mono", 17, x0, ty + 42, c["gold_hi"], ls=2.6))
        b.append(T(deg, "lt", 38, x0 - 2, ty + 94, c["on_panel"]))
        b.append(T(uni, "lt", 25, x0, ty + 134, c["on_panel_mute"]))
    b.append(double_rule(W - 64 - 120, W - 64, 446, c["gold_hi"], 1.6, 5))
    return svg(H, "".join(b), "Xinyi Hu. Master's student in Applied Statistics, University of Michigan. "
                                "Undergraduate degree in Financial Management, Nanjing University.")


# ------------------------------------------------------------------ section label
def section(c):
    b = [T("SELECTED PROJECTS", "mono", 19, 0, 52, c["ink"], ls=3.4)]
    w = measure("SELECTED PROJECTS", "mono", 19, 3.4)
    b.append(line(w + 28, 46, W - 110, 46, c["faint"]))
    b.append(T("01 — 04", "mono", 19, W, 52, c["muted"], ls=2, anchor="end"))
    return svg(84, "".join(b), "Selected projects")


# ------------------------------------------------------------------ project covers
def cover_frame(c, acc, H, idx, title, stats, repo, subtitle=None):
    b = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{c["faint"]}"/>',
         f'<rect x="0" y="0" width="6" height="{H}" rx="3" fill="{acc}"/>']
    b.append(T(idx, "mono", 22, 48, 66, acc, ls=3))
    y = 128
    for ln in title:
        b.append(T(ln, "lt", 41, 46, y, c["ink"], ls=-0.3))
        y += 50
    if subtitle:
        b.append(T(subtitle, "lt", 26, 47, y - 12, c["muted"]))
        y += 30
    y += 34
    for num, lab in stats:
        b.append(T(num, "lt", 46, 46, y, c["ink"]))
        b.append(T(lab, "mono", 17, 48, y + 30, c["muted"], ls=1.2))
        y += 104
    b.append(T(repo + "  →", "mono", 20, 48, H - 44, acc, ls=0.8))
    return b


COEFS = [("dividends", -1.103), ("earnings", -1.066), ("contracts", -1.001), ("credit facility", -0.970),
         ("repurchase", -0.956), ("revenue", -0.568), ("operating expenses", 0.561), ("risks", 0.664),
         ("loss", 0.757), ("going concern", 0.773), ("decrease", 0.893), ("net loss", 1.048)]


def cover_10k(c):
    H, acc = 640, c["gold"]
    b = cover_frame(c, acc, H, "01", ["NLP Analysis of 10-K", "Disclosures and", "Market Reactions"],
                    [("≈ 55,000", "U.S. 10-K FILINGS"), ("0.554 vs 0.363", "TEST MACRO-F1: TF-IDF VS MAJORITY CLASS")],
                    "10-k-disclosure-nlp")
    b.append(T("SELECTED TF-IDF FEATURE COEFFICIENTS", "mono", 17, 560, 66, c["muted"], ls=1.6))
    zx, sc, top, step = 842, 150 / 1.1, 116, 34
    for v in (-1.0, -0.5, 0.5, 1.0):
        x = zx + v * sc
        b.append(line(x, top - 18, x, top + step * 11 + 14, c["hair"], 1.2, ' stroke-dasharray="2 5"'))
    b.append(line(zx, top - 22, zx, top + step * 11 + 18, c["muted"], 1.2))
    for i, (name, v) in enumerate(COEFS):
        y = top + i * step
        x = zx + v * sc
        col = c["neg"] if v < 0 else acc
        b.append(line(zx, y, x, y, col, 2.4))
        b.append(f'<circle cx="{x:.1f}" cy="{y}" r="6" fill="{col}"/>')
        lx = (x - 14) if v < 0 else (zx - 14)
        b.append(T(name, "lt", 21, lx, y + 7, c["ink"], anchor="end"))
    # Coefficients refer to label 1 (zero or negative return).
    # Show economic directions rather than signed numeric ticks.
    b.append(T("Favours", "lt", 22, 708, 535, c["muted"], anchor="middle"))
    b.append(T("positive return", "lt", 22, 708, 563, c["muted"], anchor="middle"))
    b.append(T("Favours", "lt", 22, 952, 535, acc, anchor="middle"))
    b.append(T("zero or negative", "lt", 22, 952, 560, acc, anchor="middle"))
    b.append(T("return", "lt", 22, 952, 583, acc, anchor="middle"))
    b.append(T("Illustrative terms from the fitted model, not the top-ranked features.", "lt", 16, 560, H - 25, c["muted"]))
    return svg(H, "".join(b), "Project 01: NLP Analysis of 10-K Disclosures and Market Reactions. About 55,000 U.S. 10-K "
                              "filings; TF-IDF test macro-F1 0.554 versus 0.363 for the majority-class benchmark. Chart: "
                              "selected TF-IDF feature coefficients; negative coefficients favour positive return, positive coefficients favour zero or negative return.")


HOURLY = [6.0774531130274, 6.10380257922325, 6.21543027955404, 6.11137740484648, 6.05822169551458,
          5.84959040076671, 5.68974003347878, 5.72396156365625, 5.81182696621682, 5.92401523674293,
          6.04905804183715, 6.1029618606623, 6.13273068170976, 6.18669401195195, 6.20493301511314,
          6.20325634613594, 6.17853753827998, 6.15599972867298, 6.14468478442294, 6.14565717464732,
          6.15212023258342, 6.1482811500843, 6.13250304094139, 6.10132447725608]


def cover_austin(c):
    H, acc = 640, c["teal"]
    b = cover_frame(c, acc, H, "03", ["Statistical Analysis of", "Shared Micromobility", "Trip Patterns"],
                    [("3.49 M", "TRIPS · AUSTIN, TEXAS · 2021"),
                     # rq1_fit_stats.csv: R² 0.478312 (linear log distance) vs 0.535787 (adds its square)
                     ("0.478 → 0.536", "IN-SAMPLE R²: LINEAR VS QUADRATIC")],
                    "austin-micromobility-analysis")
    b.append(T("Log-distance specification · Scooter trips", "lt", 20, 48, 480, c["muted"]))
    b.append(T("MEAN LOG TRIP DURATION BY HOUR", "mono", 17, 560, 66, c["muted"], ls=1.6))
    x0, x1, y0, y1 = 612, 1030, 120, 450
    lo, hi = 5.6, 6.3
    X = lambda h: x0 + (x1 - x0) * h / 23
    Y = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
    for v in (5.7, 5.9, 6.1, 6.3):
        b.append(line(x0, Y(v), x1, Y(v), c["hair"], 1.2, ' stroke-dasharray="2 5"'))
        b.append(T(f"{v:.1f}", "mono", 17, x0 - 12, Y(v) + 6, c["muted"], anchor="end"))
    base = y1 + 16
    b.append(line(x0, base, x1, base, c["muted"], 1.2))
    pts = " ".join(f"{X(h):.1f},{Y(v):.1f}" for h, v in enumerate(HOURLY))
    b.append(f'<polygon points="{X(0):.1f},{base} {pts} {X(23):.1f},{base}" fill="{acc}" opacity="0.12"/>')
    b.append(f'<polyline points="{pts}" fill="none" stroke="{acc}" stroke-width="3" stroke-linejoin="round"/>')
    for h, v in enumerate(HOURLY):
        b.append(f'<circle cx="{X(h):.1f}" cy="{Y(v):.1f}" r="3.6" fill="{acc}"/>')
    for h in (0, 6, 12, 18, 23):
        b.append(line(X(h), base, X(h), base + 7, c["muted"], 1.2))
        b.append(T(f"{h}h", "mono", 17, X(h), base + 32, c["muted"], anchor="middle"))
    b.append(T("shortest: 6–7 AM", "lt", 21, X(6) + 14, Y(HOURLY[6]) + 34, c["ink"]))
    b.append(T("Exploratory hourly means of ln(duration in seconds),", "lt", 16, 560, H - 66, c["muted"]))
    b.append(T("Austin local time. Separate from the R² comparison.", "lt", 16, 560, H - 44, c["muted"]))
    return svg(H, "".join(b), "Project 03: Statistical Analysis of Shared Micromobility Trip Patterns. About 3.49 million "
                              "trips in Austin, Texas, 2021. In-sample R-squared of scooter trip-duration models rises from 0.478 (linear "
                              "log distance) to 0.536 (adding its square). Chart: exploratory hourly means of the natural log of "
                              "trip duration in seconds, Austin local time.")


# |SMD| before and after matching for the nine covariates with |SMD| > 0.1 before matching
# (outputs/tables/07_covariate_balance.csv, matching comparisons; unadjusted values are identical
# for the nearest-neighbour and full-matching comparisons).
BALANCE = [("Language learning time", 0.357, 0.010, 0.036), ("Socioeconomic status (ESCS)", 0.352, 0.056, 0.037),
           ("Home possessions", 0.296, 0.069, 0.021), ("Private school", 0.267, 0.093, 0.001),
           ("Home educational resources", 0.237, 0.046, 0.024), ("Cultural possessions", 0.236, 0.055, 0.027),
           ("Share of low-SES students", 0.218, 0.047, 0.019), ("Teacher training share", 0.165, 0.016, 0.000),
           ("Shortage of resources", 0.113, 0.045, 0.036)]


def cover_pisa(c):
    H, acc, soft = 640, c["blue"], c["blue_soft"]
    b = cover_frame(c, acc, H, "02", ["Additional Korean-", "Language Instruction and", "Reading Performance"],
                    [("5,868", "STUDENTS · 179 SCHOOLS · PISA 2018"), ("5", "CAUSAL ESTIMATORS COMPARED")],
                    "pisa-tutoring-causal-inference", subtitle="A Causal Inference Analysis")
    b.append(T("COVARIATE BALANCE · |STANDARDIZED MEAN DIFF.|", "mono", 17, 560, 66, c["muted"], ls=1.2))
    x0, sc, top, step = 846, 470, 132, 36
    X = lambda v: x0 + v * sc
    bottom = top + step * 8
    for v in (0.0, 0.2, 0.3):
        b.append(line(X(v), top - 22, X(v), bottom + 18, c["hair"], 1.2, ' stroke-dasharray="2 5"'))
    b.append(line(X(0.1), top - 26, X(0.1), bottom + 20, c["muted"], 1.4, ' stroke-dasharray="6 4"'))
    for i, (name, u, nn, fm) in enumerate(BALANCE):
        y = top + i * step
        b.append(line(X(min(nn, fm)), y, X(u), y, c["faint"], 2))
        b.append(f'<circle cx="{X(u):.1f}" cy="{y}" r="6" fill="none" stroke="{c["muted"]}" stroke-width="2"/>')
        b.append(f'<circle cx="{X(nn):.1f}" cy="{y}" r="6" fill="{soft}"/>')
        b.append(f'<circle cx="{X(fm):.1f}" cy="{y}" r="6" fill="{acc}"/>')
        b.append(T(name, "lt", 20, x0 - 18, y + 7, c["ink"], anchor="end"))
    ya = bottom + 44
    for v in (0.0, 0.1, 0.2, 0.3):
        b.append(T(f"{v:.1f}", "mono", 17, X(v), ya, c["muted"] if v != 0.1 else c["ink"], anchor="middle"))
    # legend with the verified maximum |SMD| per design (08_balance_summary.csv)
    ly = ya + 40
    items = [("open", c["muted"], "Before  0.357"), ("fill", soft, "Nearest-neighbour  0.093"), ("fill", acc, "Full  0.045")]
    lx = 560
    for kind, col, lab in items:
        if kind == "open":
            b.append(f'<circle cx="{lx + 6}" cy="{ly}" r="6" fill="none" stroke="{col}" stroke-width="2"/>')
        else:
            b.append(f'<circle cx="{lx + 6}" cy="{ly}" r="6" fill="{col}"/>')
        t, w = text(lab, "lt", 17, lx + 20, ly + 6, c["ink"])
        b.append(t)
        lx += 20 + w + 22
    assert lx - 22 <= W - 40, lx
    b.append(T("Nine covariates with |SMD| > 0.1 before matching are shown.", "lt", 16, 560, H - 88, c["muted"]))
    b.append(T("Both matching methods reduced all 18 observed |SMDs| below 0.1.", "lt", 16, 560, H - 66, c["muted"]))
    b.append(T("Legend: maximum |SMD| across all 18 covariates.", "lt", 16, 560, H - 44, c["muted"]))
    return svg(H, "".join(b), "Project 02: Additional Korean-Language Instruction and Reading Performance: A Causal "
                              "Inference Analysis. PISA 2018, 5,868 students in 179 schools; five causal estimators "
                              "compared. Chart: absolute standardized mean differences for nine covariates before "
                              "matching and after nearest-neighbour and full matching, against a 0.1 threshold. Maximum "
                              "absolute SMD across all 18 observed covariates: 0.357 before, 0.093 and 0.045 after, so both "
                              "matching methods reduced every observed covariate below 0.1.")

# Adjusted 2018-2024 change in the probability of "hardly any" confidence, percentage points
# (estimate, 95% CI lower, upper), copied unrounded from the institutional-confidence-gss
# repository, tables/adjusted_contrasts.csv (rows "<class> 2024-2018").
GSS = [("MAJOR COMPANIES", [("Lower/working", 11.0921972413392, 6.21367793771822, 15.9707165449601),
                            ("Middle/upper", 8.30979628006837, 3.84772380643616, 12.7718687537006)]),
       ("ORGANIZED LABOR", [("Lower/working", 2.3424498660533, -4.09967731206605, 8.78457704417265),
                            ("Middle/upper", 2.00431083252033, -4.19016027600975, 8.19878194105041)])]


def cover_gss(c):
    H, acc = 640, c["rust"]
    b = cover_frame(c, acc, H, "04", ["Business or Labor?", "Social Class Differences in", "Institutional Confidence"],
                    [("9,201", "CORE GSS RESPONDENTS · 3 SURVEY WAVES")],
                    "institutional-confidence-gss", subtitle="2018–2024")
    b.append(T("Low confidence in major", "lt", 32, 46, 442, c["ink"]))
    b.append(T("companies rose across", "lt", 32, 46, 483, c["ink"]))
    b.append(T("both class groups", "lt", 32, 46, 524, c["ink"]))
    b.append(T("ADJUSTED CHANGE IN LOW CONFIDENCE · 2018–2024", "mono", 17, 560, 66, c["muted"], ls=1.2))
    lo, hi, x0, x1 = -6.0, 18.0, 744, 1032
    X = lambda v: x0 + (x1 - x0) * (v - lo) / (hi - lo)
    top, bottom = 104, 382
    for v in (-5, 5, 10, 15):
        b.append(line(f"{X(v):.1f}", top, f"{X(v):.1f}", bottom, c["hair"], 1.2, ' stroke-dasharray="2 5"'))
    b.append(line(f"{X(0):.1f}", top - 4, f"{X(0):.1f}", bottom, c["muted"], 1.6))
    y = 132
    for group, rows in GSS:
        b.append(T(group, "mono", 15, 560, y, c["muted"], ls=1.4))
        y += 40
        for cls, est, lw, up in rows:
            b.append(line(f"{X(lw):.1f}", y, f"{X(up):.1f}", y, acc, 2.4))
            for v in (lw, up):
                b.append(line(f"{X(v):.1f}", y - 7, f"{X(v):.1f}", y + 7, acc, 2.4))
            if cls == "Lower/working":
                b.append(f'<circle cx="{X(est):.1f}" cy="{y}" r="7" fill="{acc}"/>')
            else:
                b.append(f'<circle cx="{X(est):.1f}" cy="{y}" r="6.5" fill="{c["bg"]}" stroke="{acc}" stroke-width="2.6"/>')
            b.append(T(f"{est:+.1f}", "mono", 16, X(est), y - 15, c["ink"], anchor="middle"))
            b.append(T(cls, "lt", 20, 580, y + 7, c["ink"]))
            y += 44
        y += 14
    base = bottom + 8
    b.append(line(x0, base, x1, base, c["muted"], 1.2))
    for v in (-5, 0, 5, 10, 15):
        b.append(line(f"{X(v):.1f}", base, f"{X(v):.1f}", base + 7, c["muted"], 1.2))
        b.append(T(f"{v:+d}".replace("-", "−") if v else "0", "mono", 17, X(v), base + 32, c["ink"] if v == 0 else c["muted"], anchor="middle"))
    b.append(T("Percentage-point change", "lt", 18, (x0 + x1) / 2, base + 62, c["muted"], anchor="middle"))
    ly, lx = base + 108, 560
    b.append(f'<circle cx="{lx + 7}" cy="{ly}" r="7" fill="{acc}"/>')
    t, w = text("Lower/working", "lt", 17, lx + 22, ly + 6, c["ink"]); b.append(t); lx += 22 + w + 26
    b.append(f'<circle cx="{lx + 7}" cy="{ly}" r="6.5" fill="{c["bg"]}" stroke="{acc}" stroke-width="2.6"/>')
    t, w = text("Middle/upper", "lt", 17, lx + 22, ly + 6, c["ink"]); b.append(t); lx += 22 + w + 26
    b.append(line(lx, ly, lx + 30, ly, acc, 2.4) + line(lx, ly - 7, lx, ly + 7, acc, 2.4) + line(lx + 30, ly - 7, lx + 30, ly + 7, acc, 2.4))
    t, w = text("95% CI", "lt", 17, lx + 42, ly + 6, c["ink"]); b.append(t); lx += 42 + w
    assert lx <= W - 40, lx
    b.append(T("Low confidence = “hardly any” confidence.", "lt", 16, 560, H - 88, c["muted"]))
    b.append(T("Standardized predictions from survey-weighted logistic models.", "lt", 16, 560, H - 66, c["muted"]))
    b.append(T("Regression samples: 5,716 (companies), 4,608 (labor).", "lt", 16, 560, H - 44, c["muted"]))
    return svg(H, "".join(b), "Project 04: Business or Labor? Social Class Differences in Institutional Confidence, "
                              "2018–2024. 9,201 core General Social Survey respondents across the 2018, 2022 and 2024 "
                              "waves; low confidence in major companies rose across both class groups. Low confidence means "
                              "a response of hardly any confidence. Chart: adjusted "
                              "2018 to 2024 change in the probability of low confidence, in percentage points with 95% "
                              "confidence intervals. Major companies: lower/working +11.1 (6.2 to 16.0), middle/upper "
                              "+8.3 (3.8 to 12.8). Organized labor: lower/working +2.3 (-4.1 to 8.8), middle/upper "
                              "+2.0 (-4.2 to 8.2). Standardized predictions from survey-weighted logistic models; "
                              "regression samples of 5,716 and 4,608.")


def footer(c):
    b = [double_rule(0, W, 16, c["ink"], 1.4, 5), T("XINYI HU", "mono", 17, W, 60, c["muted"], ls=3.4, anchor="end")]
    return svg(76, "".join(b), "End of profile")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    for mode, c in THEMES.items():
        for name, fn in (("hero", hero), ("section", section), ("project-10k", cover_10k), ("project-pisa", cover_pisa),
                         ("project-austin", cover_austin), ("project-gss", cover_gss),
                         ("footer", footer)):
            (OUT / f"{name}-{mode}.svg").write_text(fn(c))
    print("ok")
