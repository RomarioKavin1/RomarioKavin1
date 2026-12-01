# Draws the README's cards in the same hand-drawn style as the commit-history.com chart:
# the xkcd font, sketchy lines, its greys and its green, a light and a dark version of each.
#   python scripts/cards.py      (needs fonttools)   -> cards/*.svg
# The xkcd font is by the ipython/xkcd-font contributors, CC BY-NC 3.0.
import base64, io, json, math, os
from fontTools.ttLib import TTFont
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "cards")
FONT = os.path.join(HERE, "xkcd.ttf")
DATA = json.load(open(os.path.join(HERE, "data.json")))
SITE = "https://romariokav.in"
W = 800

THEMES = {
    "light": dict(bg="#ffffff", ink="#363636", muted="#6b7280", grid="#e5e7eb", green="#16a34a", soft="#dcfce7"),
    "dark": dict(bg="#0d1117", ink="#c9d1d9", muted="#8b949e", grid="#30363d", green="#16a34a", soft="#0f2a1a"),
}

_tt = TTFont(FONT)
_cmap, _hmtx, _upm = _tt.getBestCmap(), _tt["hmtx"], _tt["head"].unitsPerEm


def width(text, size):
    return sum(_hmtx[_cmap.get(ord(c), _cmap[ord("?")])][0] for c in text) * size / _upm


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&#39;")


def font_face(chars):
    opts = subset.Options(); opts.flavor = None; opts.layout_features = []
    s = subset.Subsetter(opts); s.populate(text="".join(sorted(set(chars)))); f = TTFont(FONT); s.subset(f)
    b = io.BytesIO(); f.save(b)
    return f'@font-face{{font-family:"xkcd";src:url(data:font/ttf;base64,{base64.b64encode(b.getvalue()).decode()}) format("truetype");}}'


def svg(name, h, body, texts, w=W):
    """body(c) returns the drawing for theme colours c; texts: every string drawn, for the font subset."""
    W = w
    for theme, c in THEMES.items():
        inner = body(c)
        doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" font-family="xkcd, \'Comic Sans MS\', cursive">'
               f'<defs><style>{font_face("".join(texts) + "0123456789")}</style>'
               '<filter id="x" filterUnits="userSpaceOnUse" x="-5" y="-5" width="110%" height="120%">'
               '<feTurbulence type="fractalNoise" baseFrequency="0.05" result="n"/>'
               '<feDisplacementMap scale="4" xChannelSelector="R" yChannelSelector="G" in="SourceGraphic" in2="n"/></filter></defs>'
               f'<rect width="{W}" height="{h}" fill="{c["bg"]}"/>{inner}</svg>')
        open(os.path.join(OUT, f"{name}-{theme}.svg"), "w").write(doc)


def text(x, y, s, size, fill, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"{a}{extra}>{esc(s)}</text>'


def line(x1, y1, x2, y2, stroke, w=1.5, extra=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" filter="url(#x)"{extra}/>'


# ---- hello ---------------------------------------------------------------------------------------
def hello():
    name, about = "hi, I'm Romario Kavin", "blockchain and full-stack engineer who also designs."
    status = "currently open to work"
    def body(c):
        u = width(name, 44)
        return (text(64, 74, name, 44, c["ink"])
                + line(64, 90, 64 + u, 92, c["green"], 3)
                + text(64, 132, about, 20, c["muted"])
                + f'<circle cx="70" cy="167" r="5" fill="{c["green"]}"/>'
                + text(84, 173, status, 17, c["ink"]))
    svg("hello", 200, body, [name, about, status])


# ---- the timeline, BC and AD ---------------------------------------------------------------------
def timeline():
    P = DATA["projects"]
    t0, t1, x0, x1, ay = -2.0, 2.0, 64, 776, 190
    X = lambda t: x0 + (t - t0) / (t1 - t0) * (x1 - x0)
    title = "my portfolio runs on BC and AD"
    right = f"{len(P)} projects"
    bc, ad = "BC: before Claude", "AD: AI dependence"
    seam = "1 AD = Dec 2024. there is no year zero."
    ticks = [(-2, "2 BC"), (-1, "1 BC"), (0, "1 AD"), (1, "2 AD")]
    hl = [p for p in P if p["hl"]]
    labels = [p["title"] for p in hl]
    def body(c):
        out = [text(64, 30, title, 22, c["ink"]), text(776, 30, right, 15, c["muted"], "end")]
        out.append(text(X(-1), 72, bc, 17, c["muted"], "middle"))
        out.append(text(X(1), 72, ad, 17, c["green"], "middle"))
        # the axis: grey through BC, green through AD, and the seam between them
        out.append(line(x0, ay, X(0), ay, c["muted"], 2))
        out.append(line(X(0), ay, x1, ay, c["green"], 3))
        out.append(line(X(0), 92, X(0), 296, c["green"], 2, ' stroke-dasharray="6 6"'))
        for t, lab in ticks:
            out.append(line(X(t), ay - 6, X(t), ay + 6, c["muted"], 1.5))
            out.append(text(X(t) + 6, ay + 26, lab, 14, c["muted"]))
        # every project a dot; same month ones stack up
        seen = {}
        for p in P:
            k = (p["y"], p["m"]); n = seen.get(k, 0); seen[k] = n + 1
            col = c["green"] if p["t"] >= 0 else c["muted"]
            r = 5.5 if p["hl"] else 3.5
            out.append(f'<circle cx="{X(p["t"]):.1f}" cy="{ay - 14 - n * 10:.1f}" r="{r}" fill="{col}" fill-opacity="{1 if p["hl"] else .55}"/>')
        # the highlights, named below the axis, alternating rows so they don't collide
        for i, p in enumerate(hl):
            x = X(p["t"]); y = 246 + (i % 2) * 26
            col = c["green"] if p["t"] >= 0 else c["ink"]
            out.append(line(x, ay + 34 if i % 2 == 0 else ay + 34, x, y - 16, c["grid"], 1))
            out.append(text(x, y, p["title"], 15, col, "middle"))
        out.append(text(X(0) + 10, 312, seam, 14, c["muted"]))
        return "".join(out)
    svg("timeline", 330, body, [title, right, bc, ad, seam] + [t[1] for t in ticks] + labels)


# ---- numbers -------------------------------------------------------------------------------------
def numbers():
    stats = [("40", "projects"), ("39", "hackathons"), ("36", "cities"), ("615,120", "km travelled")]
    title = "so far"
    def body(c):
        out = [text(64, 30, title, 22, c["ink"])]
        cw = (776 - 64) / len(stats)
        for i, (n, lab) in enumerate(stats):
            x = 64 + i * cw
            out.append(text(x, 92, n, 44, c["green"] if i == 0 else c["ink"]))
            out.append(text(x, 120, lab, 16, c["muted"]))
            if i: out.append(line(x - 18, 56, x - 18, 124, c["grid"], 1.5))
        return "".join(out)
    svg("numbers", 140, body, [title] + [s for st in stats for s in st])


# ---- highlights: a header, then one clickable row per project ------------------------------------
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def era(t):
    y = math.floor(t + 1e-6)
    return f"{-y} BC" if y < 0 else f"{y + 1} AD"


def highlights():
    title, right = "the highlights", "click one to read more"
    svg("highlights", 46, lambda c: text(64, 32, title, 22, c["ink"]) + text(776, 32, right, 15, c["muted"], "end"), [title, right])
    rows = []
    for p in sorted([p for p in DATA["projects"] if p["hl"]], key=lambda p: -p["t"]):
        when = f'{MONTHS[p["m"] - 1]} {p["y"]} / {era(p["t"])}'
        def body(c, p=p, when=when):
            ad = p["t"] >= 0
            return (line(64, 1, 776, 1, c["grid"], 1.5)
                    + f'<circle cx="72" cy="30" r="6" fill="{c["green"] if ad else c["muted"]}"/>'
                    + text(92, 37, p["title"], 22, c["ink"])
                    + text(92 + width(p["title"], 22) + 16, 37, p["line"], 15, c["muted"])
                    + text(776, 37, when, 14, c["green"] if ad else c["muted"], "end"))
        svg(f"hl-{p['slug']}", 58, body, [p["title"], p["line"], when])
        rows.append(p["slug"])
    return rows


# ---- what I build with ---------------------------------------------------------------------------
def stack():
    title, right = "what I build with", "most used, across 40 projects"
    groups = [
        ("chains", ["Ethereum", "Solidity", "World Chain", "Polygon", "Starknet", "Base", "XRPL"]),
        ("stack", ["TypeScript", "Next.js", "React", "Tailwind", "Node.js", "Python", "Swift"]),
        ("tools", ["Hardhat", "Foundry", "IPFS", "World ID", "Circle / USDC", "Supabase"]),
        ("ai", ["AI agents", "Claude", "OpenAI"]),
    ]
    def body(c):
        out = [text(64, 30, title, 22, c["ink"]), text(776, 30, right, 15, c["muted"], "end")]
        y = 74
        for g, tags in groups:
            out.append(text(64, y + 5, g, 15, c["muted"]))
            x = 150
            for tag in tags:
                w = width(tag, 16) + 24
                if x + w > 776: y += 40; x = 150
                out.append(f'<rect x="{x:.1f}" y="{y - 16:.1f}" width="{w:.1f}" height="30" rx="6" fill="none" stroke="{c["green"] if g == "ai" else c["grid"]}" stroke-width="1.5" filter="url(#x)"/>')
                out.append(text(x + 12, y + 5, tag, 16, c["ink"]))
                x += w + 10
            y += 46
        body.h = y - 46 + 30
        return "".join(out)
    body(THEMES["light"])
    svg("stack", body.h, body, [title, right] + [g for g, _ in groups] + [t for _, ts in groups for t in ts])


# ---- say hi: one small sketched chip per link ----------------------------------------------------
LINKS = [("portfolio", SITE), ("resume", f"{SITE}/romario-kavin-resume.pdf"), ("x", "https://x.com/RomarioKavin"),
         ("linkedin", "https://www.linkedin.com/in/romariokavin"), ("instagram", "https://www.instagram.com/therealromariokavin"),
         ("email", "mailto:romariokavinjr@gmail.com")]


def links():
    title = "say hi"
    svg("sayhi", 46, lambda c: text(64, 32, title, 22, c["ink"]), [title])
    for lab, _ in LINKS:
        w = round(width(lab, 17) + 40)
        def body(c, lab=lab, w=w):
            return (f'<rect x="4" y="5" width="{w - 8}" height="34" rx="7" fill="none" stroke="{c["green"] if lab == "portfolio" else c["grid"]}" stroke-width="1.5" filter="url(#x)"/>'
                    + text(w / 2, 28, lab, 17, c["ink"], "middle"))
        svg(f"link-{lab}", 44, body, [lab], w)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    hello(); timeline(); numbers(); stack(); links()
    print("highlights:", " ".join(highlights()))
