# Draws the README's cards from GitHub's own data, in the style of the commit-history.com chart
# (xkcd font, sketchy lines, light and dark). Run daily by .github/workflows/cards.yml; nothing to edit by hand.
#   GITHUB_TOKEN=... python scripts/cards.py      (needs fonttools)
# The xkcd font is by the ipython/xkcd-font contributors, CC BY-NC 3.0.
import base64, io, json, os, urllib.request
from collections import Counter
from fontTools.ttLib import TTFont
from fontTools import subset

USER = "RomarioKavin1"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "cards")
FONT = os.path.join(HERE, "xkcd.ttf")
W = 800
THEMES = {
    "light": dict(bg="#ffffff", ink="#363636", muted="#6b7280", grid="#e5e7eb", green="#16a34a"),
    "dark": dict(bg="#0d1117", ink="#c9d1d9", muted="#8b949e", grid="#30363d", green="#16a34a"),
}

QUERY = """query($login: String!, $after: String) { user(login: $login) {
  name bio createdAt followers { totalCount }
  contributionsCollection { contributionCalendar { totalContributions } }
  repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100, after: $after) {
    totalCount pageInfo { hasNextPage endCursor }
    nodes { stargazerCount languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } } } } }"""


def github():
    token = os.environ.get("GITHUB_TOKEN") or os.popen("gh auth token").read().strip()
    user, repos, after = None, [], None
    while True:
        req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY, "variables": {"login": USER, "after": after}}).encode(),
                                     {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
        u = json.load(urllib.request.urlopen(req))["data"]["user"]
        user = user or u; r = u["repositories"]; repos += r["nodes"]
        if not r["pageInfo"]["hasNextPage"]: break
        after = r["pageInfo"]["endCursor"]
    return user, repos


_tt = TTFont(FONT)
_cmap, _hmtx, _upm = _tt.getBestCmap(), _tt["hmtx"], _tt["head"].unitsPerEm
width = lambda s, size: sum(_hmtx[_cmap.get(ord(c), _cmap[ord("?")])][0] for c in s) * size / _upm
esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&#39;")
clean = lambda s: "".join(c if ord(c) in _cmap else "" for c in s).strip()   # the font has no emoji or accents


def font_face(chars):
    opts = subset.Options(); opts.layout_features = []; opts.drop_tables += ["FFTM"]
    s = subset.Subsetter(opts); s.populate(text="".join(sorted(set(chars)))); f = TTFont(FONT); s.subset(f)
    b = io.BytesIO(); f.save(b)
    return f'@font-face{{font-family:"xkcd";src:url(data:font/ttf;base64,{base64.b64encode(b.getvalue()).decode()}) format("truetype");}}'


def svg(name, h, body, texts):
    for theme, c in THEMES.items():
        doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" font-family="xkcd, \'Comic Sans MS\', cursive">'
               f'<defs><style>{font_face("".join(texts) + "0123456789,.%")}</style>'
               '<filter id="x" filterUnits="userSpaceOnUse" x="-5" y="-5" width="110%" height="120%">'
               '<feTurbulence type="fractalNoise" baseFrequency="0.05" result="n"/>'
               '<feDisplacementMap scale="4" xChannelSelector="R" yChannelSelector="G" in="SourceGraphic" in2="n"/></filter></defs>'
               f'<rect width="{W}" height="{h}" fill="{c["bg"]}"/>{body(c)}</svg>')
        open(os.path.join(OUT, f"{name}-{theme}.svg"), "w").write(doc)


def text(x, y, s, size, fill, anchor="start"):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"{a}>{esc(s)}</text>'


def line(x1, y1, x2, y2, stroke, w=1.5):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" filter="url(#x)"/>'


def intro(u, repos):
    name, bio = clean(u["name"] or USER), clean(u["bio"] or "")
    since = f'on GitHub since {u["createdAt"][:4]}'
    stats = [(f'{u["contributionsCollection"]["contributionCalendar"]["totalContributions"]:,}', "contributions, last year"),
             (f'{len(repos):,}', "public repos"), (f'{sum(r["stargazerCount"] for r in repos):,}', "stars"), (f'{u["followers"]["totalCount"]:,}', "followers")]
    top = 132 if bio else 108
    def body(c):
        out = [text(64, 64, name, 44, c["ink"]), line(64, 80, 64 + width(name, 44), 82, c["green"], 3), text(776, 64, since, 15, c["muted"], "end")]
        if bio: out.append(text(64, 116, bio, 18, c["muted"]))
        cw = (776 - 64) / len(stats)
        for i, (n, lab) in enumerate(stats):
            x = 64 + i * cw
            out += [text(x, top + 40, n, 40, c["green"] if i == 0 else c["ink"]), text(x, top + 66, lab, 15, c["muted"])]
            if i: out.append(line(x - 16, top + 6, x - 16, top + 72, c["grid"]))
        return "".join(out)
    svg("intro", top + 92, body, [name, bio, since] + [s for st in stats for s in st])


def languages(repos):
    size, colour = Counter(), {}
    for r in repos:
        for e in r["languages"]["edges"]:
            size[e["node"]["name"]] += e["size"]; colour[e["node"]["name"]] = e["node"]["color"] or "#8b949e"
    total = sum(size.values()) or 1
    top = [(k, v / total) for k, v in size.most_common(6)]
    top.append(("other", 1 - sum(p for _, p in top)))
    title, right = "what my code is written in", f"by size, across {len(repos)} public repos"
    def body(c):
        out = [text(64, 30, title, 22, c["ink"]), text(776, 30, right, 15, c["muted"], "end")]
        x = 64
        for k, p in top:
            w = p * 712
            if w > 0.5: out.append(f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="22" fill="{colour.get(k, c["grid"])}" filter="url(#x)"/>')
            x += w
        for i, (k, p) in enumerate(top):
            lx, ly = 64 + (i % 4) * 178, 108 + (i // 4) * 30
            out += [f'<circle cx="{lx + 6}" cy="{ly - 5}" r="6" fill="{colour.get(k, c["grid"])}"/>', text(lx + 20, ly, f"{k} {p * 100:.1f}%", 16, c["ink"])]
        return "".join(out)
    svg("languages", 160, body, [title, right] + [f"{k} " for k, _ in top])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    u, repos = github()
    intro(u, repos); languages(repos)
    print("cards drawn for", USER)
