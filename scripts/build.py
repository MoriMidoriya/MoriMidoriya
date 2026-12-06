"""Builds every SVG panel of the profile README.

Run:  python scripts/build.py
Uses only the Python standard library. Reads public GitHub data, so no token
is needed (a GITHUB_TOKEN env var is used when present, to avoid rate limits).
If GitHub can't be reached, nothing is overwritten and the last panels stay.
"""
import json
import math
import os
import re
import sys
import urllib.request
from datetime import date, timedelta
from html import escape
from pathlib import Path

# ----------------------------------------------------------------- settings
USER = "MoriMidoriya"
TAGLINE = "i make useful niche stuff when i'm bored"
FEATURED = 4  # number of project cards
STACK = [
    ("LANGUAGES", ["Python", "Java", "Scala", "TypeScript", "SQL"]),
    ("ML / DATA", ["PyTorch", "TensorFlow", "Keras", "scikit-learn", "NumPy",
                   "Pandas", "SciPy", "Matplotlib", "Plotly"]),
    ("TOOLS", ["MySQL", "Blender", "GIMP", "Canva", "Notion", "Windows Terminal"]),
]
LINKS = [("linkedin", "LINKEDIN"), ("x", "X / TWITTER"), ("repos", "ALL REPOS")]

OUT = Path(__file__).resolve().parent.parent / "assets"

# ------------------------------------------------------------------ palette
BG = "#08080c"
PANEL = "#0e0e14"
LINE = "#2b1217"
RED = "#e11d2e"
HOT = "#ff4655"
DEEP = "#7a0f1a"
BONE = "#ece7e1"
MUTED = "#8a8592"
DIM = "#17171e"
STEEL = "#aab2c0"
MONO = "'JetBrains Mono','Fira Code','Cascadia Code',Consolas,'SF Mono',Menlo,monospace"
LEVELS = ["#17171e", "#4a0f17", "#7d1320", "#b81829", "#ff3346"]


# ---------------------------------------------------------------- fetching
def get(url, as_json=True):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-builder"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8")
    return json.loads(body) if as_json else body


def fetch():
    user = get(f"https://api.github.com/users/{USER}")
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
    own = [r for r in repos if not r["fork"]]
    langs = {}
    for r in own:
        for name, size in get(r["languages_url"]).items():
            langs[name] = langs.get(name, 0) + size
    page = get(f"https://github.com/users/{USER}/contributions", as_json=False)
    cells = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        cells[re.search(r'id="([^"]+)"', tag).group(1)] = {
            "date": date.fromisoformat(re.search(r'data-date="([^"]+)"', tag).group(1)),
            "level": int(re.search(r'data-level="(\d)"', tag).group(1)),
            "count": 0,
        }
    for cid, tip in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', page):
        m = re.match(r"\s*(\d+) contribution", tip)
        if cid in cells and m:
            cells[cid]["count"] = int(m.group(1))
    days = sorted(cells.values(), key=lambda d: d["date"])
    if not days:
        raise RuntimeError("no contribution data found")
    return user, own, langs, days


# ------------------------------------------------------------------ helpers
def wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


def fmt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def frame(w, h, label, body, extra_defs="", extra_css=""):
    """Shared panel chrome: dark card, title strip, corner ticks, scanlines."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">
<defs>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" opacity=".28"/></pattern>
<linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset=".5" stop-color="{HOT}"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<clipPath id="card"><rect width="{w}" height="{h}" rx="14"/></clipPath>
{extra_defs}
</defs>
<style>
text{{font-family:{MONO}}}
.lab{{font-size:11px;letter-spacing:3px;fill:{MUTED}}}
.sweep{{animation:sweep 5s ease-in-out infinite}}
@keyframes sweep{{0%,100%{{transform:translateX(-30%)}}50%{{transform:translateX(30%)}}}}
.pulse{{animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}
{extra_css}
</style>
<g clip-path="url(#card)">
<rect width="{w}" height="{h}" fill="{PANEL}"/>
{body}
<rect width="{w}" height="{h}" fill="url(#scan)"/>
<rect class="sweep" x="0" y="0" width="{w}" height="2" fill="url(#edge)"/>
</g>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="13.5" fill="none" stroke="{LINE}" stroke-width="1.5"/>
</svg>
"""


def title(label, w, num):
    return (f'<text x="26" y="34" class="lab"><tspan fill="{HOT}">{num}</tspan> // {escape(label)}</text>'
            f'<circle class="pulse" cx="{w - 30}" cy="30" r="3.5" fill="{HOT}"/>'
            f'<line x1="26" y1="48" x2="{w - 26}" y2="48" stroke="{LINE}"/>')


# -------------------------------------------------------------- header.svg
TOMOE = ('<g id="tomoe"><circle r="5"/>'
         '<path d="M-4.6,-1.9 C-9.5,-9 -5.5,-15.5 3,-15.5 C-1.8,-12.5 -1.6,-7.5 3.4,-3.6Z"/></g>')
BLADE = ('<path id="leaf" d="M0,-5 C9,-13 10,-24 0,-33.5 C-10,-24 -9,-13 0,-5Z" fill="#7c0d18" stroke="#0a0306" stroke-width=".6" stroke-linejoin="round"/>'
         '<g id="petal"><path d="M0,-4 C6.5,-12 7.5,-21 0,-30 C-7.5,-21 -6.5,-12 0,-4Z" fill="url(#petal)" stroke="#0a0306" stroke-width=".7" stroke-linejoin="round"/>'
         '<path d="M0,-7 C2.2,-11 2.2,-15 0,-19 C-2.2,-15 -2.2,-11 0,-7Z" fill="#12040a"/>'
         '<path d="M0,-19 L0,-28" stroke="#5a0a10" stroke-width=".5"/></g>'
         '<path id="spark" d="M0,-3.6 L.8,-.8 L3.6,0 L.8,.8 L0,3.6 L-.8,.8 L-3.6,0 L-.8,-.8Z"/>')
EYE_OPEN = "M-78,6 Q-34,-50 14,-40 Q56,-30 78,-4 Q40,38 -8,36 Q-50,32 -78,6Z"
EYE_SHUT = "M-78,6 Q-34,6 14,2 Q56,-2 78,-4 Q40,2 -8,6 Q-50,8 -78,6Z"
BLINK = 'dur="7s" repeatCount="indefinite" keyTimes="0;0.44;0.47;0.5;0.9;0.925;0.95;1"'


def eye(uid, cx, cy, flip):
    blink = f'<animate attributeName="d" {BLINK} values="{";".join([EYE_OPEN, EYE_OPEN, EYE_SHUT, EYE_OPEN, EYE_OPEN, EYE_SHUT, EYE_OPEN, EYE_OPEN])}"/>'
    tomoe = "".join(f'<use xlink:href="#tomoe" transform="rotate({a}) translate(0,-20)"/>' for a in (0, 120, 240))
    leaves = "".join(f'<use xlink:href="#leaf" transform="rotate({a + 22.5})"/>' for a in range(0, 360, 45))
    petals = "".join(f'<use xlink:href="#petal" transform="rotate({a})"/>' for a in range(0, 360, 45))
    sparks = "".join(f'<use class="tw" xlink:href="#spark" transform="translate({x},{y}) scale({k})" fill="{c}" style="animation-delay:-{d}s"/>'
                     for x, y, k, c, d in ((-22, 9, 1, "#fff", 0), (24, 16, 1.2, "#fff", .9), (-25, -4, .7, "#ffd27a", 1.6),
                                           (17, -22, .6, "#ffd27a", .4), (-12, 26, .6, "#ffd27a", 2.1)))
    return f"""<g transform="translate({cx},{cy}) scale({-1.3 if flip else 1.3},1.3)">
<ellipse class="aura" rx="96" ry="54" fill="url(#aura)"/>
<clipPath id="lid{uid}"><path d="{EYE_OPEN}">{blink}</path></clipPath>
<g clip-path="url(#lid{uid})">
<rect x="-90" y="-60" width="180" height="120" fill="url(#sclera)"/>
<g class="look">
<circle r="35" fill="url(#iris)"/>
<circle r="35" fill="none" stroke="#12060a" stroke-width="3.5"/>
<g class="rays" stroke="#3a060c" stroke-width=".7" opacity=".55">{"".join(f'<line x1="0" y1="-9" x2="0" y2="-33" transform="rotate({a})"/>' for a in range(0, 360, 15))}</g>
<g class="stage1" fill="#0b0508"><circle r="20" fill="none" stroke="#0b0508" stroke-width="1.3"/><g class="spin">{tomoe}</g><circle r="7.5"/></g>
<g class="stage2"><circle r="35" fill="url(#night)"/><g class="spin2">{leaves}{petals}<circle r="5.5" fill="#070205"/></g>{sparks}<circle r="35" fill="none" stroke="#12060a" stroke-width="3.5"/></g>
<circle cx="-11" cy="-13" r="4.2" fill="#fff" opacity=".8"/><circle cx="9" cy="12" r="1.8" fill="#fff" opacity=".45"/>
</g>
<rect x="-90" y="-60" width="180" height="120" fill="url(#lidshade)"/>
</g>
<path d="{EYE_OPEN}" fill="none" stroke="#050507" stroke-width="3.2" stroke-linejoin="round">{blink}</path>
</g>"""


def header(user):
    w, h = 880, 340
    name = (user.get("name") or USER).upper()
    line = f"> {TAGLINE}"
    cw, n = 9.0, len(line)
    tx = (w - n * cw) / 2
    # typewriter: reveal one character per step, hold, then restart
    steps = [fmt(i * cw) for i in range(n + 1)]
    kt = [fmt(0.3 * i / n) for i in range(n + 1)]
    typing = f'values="{";".join(steps + [steps[-1]])}" keyTimes="{";".join(kt + ["1"])}" calcMode="discrete" dur="12s" repeatCount="indefinite"'
    embers = ""
    for i in range(22):
        x = 30 + (i * 137) % 820
        dur = 6 + (i * 7) % 6
        embers += (f'<circle class="ember" cx="{x}" cy="{h + 6}" r="{1 + (i % 3) * .6}" fill="{HOT if i % 2 else RED}" '
                   f'style="animation-duration:{dur}s;animation-delay:-{(i * 1.7) % dur:.1f}s"/>')
    defs = f"""{TOMOE}{BLADE}
<radialGradient id="glow" cx=".5" cy=".38" r=".7"><stop offset="0" stop-color="#3a0910"/><stop offset=".55" stop-color="#12070b"/><stop offset="1" stop-color="{BG}"/></radialGradient>
<radialGradient id="aura"><stop offset="0" stop-color="{RED}" stop-opacity=".5"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>
<radialGradient id="iris"><stop offset="0" stop-color="#ff6a5e"/><stop offset=".45" stop-color="#e3172a"/><stop offset="1" stop-color="#6d0a14"/></radialGradient>
<linearGradient id="petal" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#d81a1c"/><stop offset=".55" stop-color="#ff3b26"/><stop offset="1" stop-color="#ff8a4a"/></linearGradient>
<radialGradient id="night" cx=".5" cy=".78" r=".8"><stop offset="0" stop-color="#b3260f"/><stop offset=".45" stop-color="#3a0709"/><stop offset="1" stop-color="#090306"/></radialGradient>
<radialGradient id="sclera"><stop offset="0" stop-color="#f6f1ec"/><stop offset=".7" stop-color="#d9d0cb"/><stop offset="1" stop-color="#8d7f80"/></radialGradient>
<linearGradient id="lidshade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".75"/><stop offset=".42" stop-color="#000" stop-opacity="0"/></linearGradient>
<clipPath id="type"><rect x="{fmt(tx)}" y="282" height="26" width="0"><animate attributeName="width" {typing}/></rect></clipPath>"""
    css = f"""
.spin{{animation:spin 5s linear infinite}}
.spin2{{animation:spin 26s linear infinite}}
.tw{{animation:pulse 2.6s ease-in-out infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.stage1{{animation:s1 16s ease-in-out infinite}}
.stage2{{animation:s2 16s ease-in-out infinite}}
@keyframes s1{{0%,46%{{opacity:1;transform:scale(1)}}52%,94%{{opacity:0;transform:scale(.4)}}100%{{opacity:1;transform:scale(1)}}}}
@keyframes s2{{0%,46%{{opacity:0;transform:scale(.25) rotate(-90deg)}}56%,92%{{opacity:1;transform:scale(1) rotate(0deg)}}98%,100%{{opacity:0;transform:scale(.25) rotate(60deg)}}}}
.look{{animation:look 11s ease-in-out infinite}}
@keyframes look{{0%,18%,100%{{transform:translate(0,-2px)}}24%,40%{{transform:translate(-9px,-1px)}}48%,70%{{transform:translate(8px,-3px)}}78%{{transform:translate(0,-2px)}}}}
.aura{{animation:aura 4s ease-in-out infinite}}
@keyframes aura{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
.ember{{animation:rise linear infinite}}
@keyframes rise{{0%{{transform:translate(0,0);opacity:0}}12%{{opacity:.9}}100%{{transform:translate(26px,-{h + 30}px);opacity:0}}}}
.name{{font-size:38px;font-weight:700;letter-spacing:11px;text-anchor:middle}}
.gl{{animation:gl 7s steps(1) infinite}}
@keyframes gl{{0%,100%{{transform:translate(0,0);opacity:0}}91%{{transform:translate(-5px,1px);opacity:.9}}93%{{transform:translate(4px,-2px);opacity:.9}}95%{{transform:translate(-2px,2px);opacity:.9}}97%{{opacity:0}}}}
.caret{{animation:pulse .9s steps(1) infinite}}
"""
    body = f"""<rect width="{w}" height="{h}" fill="url(#glow)"/>
{embers}
{eye("L", 292, 120, False)}
{eye("R", 588, 120, True)}
<text class="name gl" x="{w / 2}" y="252" fill="{HOT}">{escape(name)}</text>
<text class="name" x="{w / 2}" y="252" fill="{BONE}">{escape(name)}</text>
<text x="{w / 2}" y="274" text-anchor="middle" font-size="12" letter-spacing="5" fill="{MUTED}">@{escape(USER)}</text>
<g clip-path="url(#type)"><text x="{fmt(tx)}" y="300" font-size="15" fill="{HOT}" textLength="{fmt(n * cw)}" lengthAdjust="spacingAndGlyphs">{escape(line)}</text></g>
<rect class="caret" y="287" width="8" height="16" fill="{HOT}"><animate attributeName="x" values="{";".join(fmt(tx + float(s) + 2) for s in steps + [steps[-1]])}" keyTimes="{";".join(kt + ["1"])}" calcMode="discrete" dur="12s" repeatCount="indefinite"/></rect>"""
    return frame(w, h, f"{name} profile header", body, defs, css)


# -------------------------------------------------------------- arcade.svg
def streaks(days):
    today = date.today()
    past = [d for d in days if d["date"] <= today]
    best = run = 0
    for d in past:
        run = run + 1 if d["count"] else 0
        best = max(best, run)
    cur = 0
    tail = past[:-1] if past and not past[-1]["count"] else past  # today may still be empty
    for d in reversed(tail):
        if not d["count"]:
            break
        cur += 1
    return cur, best


def arcade(days):
    w, h, pitch, size = 880, 262, 14, 10
    first = days[0]["date"] - timedelta(days=(days[0]["date"].weekday() + 1) % 7)  # Sunday on/before
    cols = (days[-1]["date"] - first).days // 7 + 1
    gx, gy = (w - cols * pitch) / 2 + 2, 122
    total_cells = 7 * cols - 1
    dur, travel = 46, 0.93
    cur, best = streaks(days)
    total = sum(d["count"] for d in days)
    active = sum(1 for d in days if d["count"])

    cells, months, seen = "", "", None
    for d in days:
        off = (d["date"] - first).days
        c, r = off // 7, off % 7
        x, y = gx + c * pitch, gy + r * pitch
        cells += f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{size}" height="{size}" rx="2.5" fill="{DIM}"/>'
        if d["count"]:
            i = r * cols + (c if r % 2 == 0 else cols - 1 - c)  # order along the serpentine route
            t = travel * i / total_cells
            cells += (f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{size}" height="{size}" rx="2.5" fill="{LEVELS[max(d["level"], 1)]}">'
                      f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="1;1;0.08;0.08;1" '
                      f'keyTimes="0;{fmt(t)};{fmt(min(t + 0.004, 0.95))};0.965;1"/></rect>')
        if d["date"].day <= 7 and r == 0 and seen != d["date"].month:
            seen = d["date"].month
            months += f'<text x="{fmt(x)}" y="{gy - 9}" font-size="9" letter-spacing="1" fill="{MUTED}">{d["date"].strftime("%b").upper()}</text>'

    half = size / 2
    route = f"M{fmt(gx + half)},{fmt(gy + half)}"
    for r in range(7):
        route += f" H{fmt(gx + half + (cols - 1) * pitch if r % 2 == 0 else gx + half)}"
        if r < 6:
            route += f" V{fmt(gy + half + (r + 1) * pitch)}"

    def mover(delay, inner, rotate=""):
        return (f'<g>{inner}<animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" {rotate} '
                f'keyTimes="0;{fmt(delay)};{fmt(travel + delay)};1" keyPoints="0;0;1;1" path="{route}"/></g>')

    def jaw(sign):
        return (f'<path d="M-7,0 A7,7 0 0 {1 if sign < 0 else 0} 7,0 L0,0Z" fill="{BONE}">'
                f'<animateTransform attributeName="transform" type="rotate" values="0;{sign * 32};0" dur=".32s" repeatCount="indefinite"/></path>')

    star = ('<path d="M0,-8 L2.2,-2.2 L8,0 L2.2,2.2 L0,8 L-2.2,2.2 L-8,0 L-2.2,-2.2Z" fill="{c}" stroke="#05050a" stroke-width=".8">'
            '<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur=".7s" repeatCount="indefinite"/></path>'
            '<circle r="1.6" fill="#05050a"/>')
    actors = (mover(0.036, star.format(c=STEEL)) + mover(0.02, star.format(c=HOT))
              + mover(0, f'<circle r="10" fill="{HOT}" opacity=".22"/>{jaw(-1)}{jaw(1)}', 'rotate="auto"'))

    hud = ""
    for i, (k, v) in enumerate([("SCORE", total), ("STREAK", f"{cur}d"), ("BEST RUN", f"{best}d"), ("ACTIVE DAYS", active)]):
        x = 26 + i * 212
        hud += (f'<text x="{x}" y="72" class="lab" font-size="10">{k}</text>'
                f'<text x="{x}" y="97" font-size="22" font-weight="700" fill="{BONE if i else HOT}">{v}</text>')
    legend = f'<text x="{w - 142}" y="{h - 17}" font-size="9" fill="{MUTED}" text-anchor="end">LESS</text>'
    for i, col in enumerate(LEVELS):
        legend += f'<rect x="{w - 134 + i * 14}" y="{h - 26}" width="10" height="10" rx="2.5" fill="{col}"/>'
    legend += f'<text x="{w - 60}" y="{h - 17}" font-size="9" fill="{MUTED}">MORE</text>'
    legend += f'<text x="26" y="{h - 17}" font-size="9" letter-spacing="2" fill="{MUTED}">COMMITS EATEN: LAST 12 MONTHS</text>'
    body = title("COMMIT HUNT", w, "02") + hud + months + cells + actors + legend
    return frame(w, h, f"Contribution arcade: {total} contributions in the last year", body)


# --------------------------------------------------------------- stats.svg
def stats(user, repos, langs, days):
    w, h = 880, 236
    rows = [
        ("PUBLIC REPOS", user["public_repos"]),
        ("STARS EARNED", sum(r["stargazers_count"] for r in repos)),
        ("FOLLOWERS", user["followers"]),
        ("CONTRIBUTIONS / YR", sum(d["count"] for d in days)),
        ("ON GITHUB SINCE", user["created_at"][:4]),
    ]
    left = ""
    for i, (k, v) in enumerate(rows):
        y = 82 + i * 30
        left += (f'<g class="row" style="animation-delay:{i * .12:.2f}s"><text x="26" y="{y}" font-size="12" letter-spacing="2" fill="{MUTED}">{k}</text>'
                 f'<line x1="212" y1="{y - 4}" x2="330" y2="{y - 4}" stroke="{LINE}" stroke-dasharray="2 5"/>'
                 f'<text x="398" y="{y}" font-size="16" font-weight="700" fill="{BONE}" text-anchor="end">{v}</text></g>')
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    whole = sum(langs.values()) or 1
    bx, bw = 470, 300
    right = f'<text x="{bx}" y="76" class="lab" font-size="10">MOST USED LANGUAGES</text>'
    for i, (name, size) in enumerate(top):
        y = 98 + i * 26
        pct = 100 * size / whole
        fill = max(bw * size / top[0][1], 4)
        right += (f'<text x="{bx}" y="{y + 9}" font-size="12" fill="{BONE}">{escape(name[:16])}</text>'
                  f'<rect x="{bx + 128}" y="{y}" width="{bw - 128}" height="10" rx="5" fill="{DIM}"/>'
                  f'<rect class="bar" x="{bx + 128}" y="{y}" width="{fmt(fill * (bw - 128) / bw)}" height="10" rx="5" fill="url(#bar)" style="animation-delay:{.2 + i * .15:.2f}s"/>'
                  f'<text x="{bx + bw + 12}" y="{y + 9}" font-size="11" fill="{MUTED}">{pct:.1f}%</text>')
    defs = f'<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{DEEP}"/><stop offset="1" stop-color="{HOT}"/></linearGradient>'
    css = """
.row{opacity:0;animation:in .6s ease-out forwards}
@keyframes in{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}
.bar{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:grow 1.2s cubic-bezier(.2,.8,.2,1) forwards}
@keyframes grow{to{transform:scaleX(1)}}
"""
    body = title("DOSSIER", w, "01") + left + f'<line x1="434" y1="64" x2="434" y2="{h - 24}" stroke="{LINE}"/>' + right
    return frame(w, h, "GitHub stats", body, defs, css)


# --------------------------------------------------------------- stack.svg
def stack():
    w, pad, ch, gap = 880, 26, 7.3, 10
    y, body = 78, ""
    k = 0
    for group, items in STACK:
        body += f'<text x="{pad}" y="{y + 5}" class="lab" font-size="10">{group}</text>'
        x = 150
        for item in items:
            cw = len(item) * ch + 26
            if x + cw > w - pad:
                x, y = 150, y + 38
            body += (f'<g class="chip" style="animation-delay:{k * .07:.2f}s"><rect x="{fmt(x)}" y="{y - 14}" width="{fmt(cw)}" height="28" rx="14" fill="{DIM}" stroke="{LINE}"/>'
                     f'<circle cx="{fmt(x + 13)}" cy="{y}" r="2.5" fill="{HOT}"/>'
                     f'<text x="{fmt(x + 21)}" y="{y + 4}" font-size="12" fill="{BONE}">{escape(item)}</text></g>')
            x += cw + gap
            k += 1
        y += 44
    h = y - 6
    css = """
.chip{opacity:0;animation:pop .5s ease-out forwards}
@keyframes pop{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
"""
    return frame(w, h, "Tech stack", title("ARSENAL", w, "03") + body, "", css)


# ------------------------------------------------------------- project-N.svg
def project(repo, idx):
    w, h = 430, 168
    desc = wrap(repo["description"] or "No description yet.", 50)[:3]
    lines = "".join(f'<text x="22" y="{92 + i * 19}" font-size="12" fill="{MUTED}">{escape(l)}</text>' for i, l in enumerate(desc))
    name = repo["name"] if len(repo["name"]) <= 26 else repo["name"][:25] + "…"
    body = (f'<text x="22" y="34" class="lab" font-size="10"><tspan fill="{HOT}">04.{idx}</tspan> // PROJECT</text>'
            f'<circle class="pulse" cx="{w - 26}" cy="30" r="3" fill="{HOT}" style="animation-delay:{idx * .4:.1f}s"/>'
            f'<text x="22" y="66" font-size="19" font-weight="700" fill="{BONE}">{escape(name)}</text>{lines}'
            f'<circle cx="27" cy="{h - 22}" r="4.5" fill="{HOT}"/>'
            f'<text x="39" y="{h - 18}" font-size="11" fill="{BONE}">{escape(repo["language"] or "Misc")}</text>'
            f'<text x="{w - 22}" y="{h - 18}" font-size="11" fill="{MUTED}" text-anchor="end">★ {repo["stargazers_count"]}   OPEN →</text>')
    return frame(w, h, f'Project: {repo["name"]}', body)


def link_button(label):
    w, h = 250, 46
    body = (f'<circle class="pulse" cx="24" cy="23" r="3.5" fill="{HOT}"/>'
            f'<text x="{w / 2 + 6}" y="28" font-size="12" letter-spacing="3" fill="{BONE}" text-anchor="middle">{escape(label)}</text>')
    return frame(w, h, label, body)


# --------------------------------------------------------------------- main
def main():
    try:
        user, repos, langs, days = fetch()
    except Exception as e:  # keep the last good panels if GitHub is unreachable
        print(f"fetch failed, keeping existing panels: {e}")
        return 0
    OUT.mkdir(exist_ok=True)
    picks = [r for r in repos if r["name"].lower() != USER.lower()]
    picks.sort(key=lambda r: (r["stargazers_count"], r["pushed_at"]), reverse=True)
    files = {
        "header.svg": header(user),
        "stats.svg": stats(user, repos, langs, days),
        "arcade.svg": arcade(days),
        "stack.svg": stack(),
        **{f"project-{i}.svg": project(r, i) for i, r in enumerate(picks[:FEATURED], 1)},
        **{f"link-{key}.svg": link_button(label) for key, label in LINKS},
    }
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8", newline="\n")
    # keep the project links in the README in step with the cards
    readme = OUT.parent / "README.md"
    if readme.exists():
        chosen = picks[:FEATURED]
        cards = ""
        for i, r in enumerate(chosen, 1):
            cards += f'<a href="{r["html_url"]}"><img src="./assets/project-{i}.svg" width="49%" alt="{escape(r["name"])}" /></a>\n'
            if i % 2 == 0 and i < len(chosen):
                cards += "<br />\n"
        text = readme.read_text(encoding="utf-8")
        text = re.sub(r"(<!--PROJECTS:START-->).*?(<!--PROJECTS:END-->)",
                      lambda m: m.group(1) + "\n" + cards + m.group(2), text, flags=re.S)
        readme.write_text(text, encoding="utf-8", newline="\n")
    print(f"built {len(files)} panels in {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
