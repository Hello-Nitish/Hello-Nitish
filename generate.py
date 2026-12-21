"""Executive Studio: builds the animated profile images from public GitHub data and Chennai weather.

Stdlib only. GITHUB_TOKEN is optional (raises the API rate limit).
Outputs (assets/): office, summary, capabilities, project-*, report (all .svg).
"""
import json
import os
import textwrap
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = "Hello-Nitish"
NAME = "NITISH KUMAR P"
SKIP = {"Atlantor", "claude-sop-skills", USER}  # not showcased
SHELF = ["Python", "Go", "HTML", "CSS", "JavaScript"]  # only the languages the profile claims
SPINES = ["#c9a45c", "#7d2e36", "#2f5d50", "#35557a", "#8a6a3f"]
MID = 'text-anchor="middle"'
IST = timezone(timedelta(hours=5, minutes=30))
OUT = Path(__file__).parent / "assets"
MONO = "font-family:'Courier New',monospace;font-weight:700"
SERIF = "font-family:Georgia,'Times New Roman',serif"
NAVY, PANEL, BRASS, GOLD, IVORY, MUTED, MINT = "#1b2233", "#232c42", "#b08d57", "#e7c983", "#f1ead8", "#b9a98d", "#9fe0c0"

PROJECTS = [
    dict(repo="Interview_IQ", slug="interviewiq", title="InterviewIQ", kicker="AI PLACEMENT COACH",
         why="Static question banks and blind resume scanners do not prepare anyone for a real interview. "
             "InterviewIQ reads a resume and a job description, finds the gaps, tests the candidate, "
             "and turns the result into a 7-day study plan.",
         steps=["Resume + JD", "Fit analysis", "Question bank", "Test + voice", "Readiness", "7-day plan"],
         stack="Go · Python · Google Gemini"),
    dict(repo="Portfolio", slug="portfolio", title="Portfolio", kicker="PERSONAL WEBSITE",
         why="One home for my profile, experience and work. It is a fast static site with no framework "
             "and no build step, published on GitHub Pages at nitishkumar.online.",
         steps=["Home", "Experience", "Education", "Awards", "Volunteering", "Blogs", "Contact"],
         stack="HTML · CSS · JavaScript"),
    dict(repo="PROJECT", slug="face-recognition", title="Face recognition with SVM", kicker="MACHINE-LEARNING NOTEBOOK",
         why="A hands-on classifier: turn face images into feature vectors and train a Support Vector "
             "Machine to tell three people apart, then measure how often it is right.",
         steps=["Load images", "Grayscale", "Flatten", "80/20 split", "Train SVC", "Accuracy"],
         stack="Python · scikit-learn"),
]
CAPS = [
    ("AI & automation", "Prototyping with generative AI, exploring agentic workflows and automating routine steps with n8n.",
     ["Generative AI", "Vibe Coding", "Agentic AI", "n8n"]),
    ("Languages", "What the projects on this page are written in: Python and Go for apps, the web trio for this site.",
     ["Python", "Go", "HTML", "CSS", "JavaScript"]),
    ("Data & productivity", "How I analyse, present and design: dashboards, office tooling, Linux and visual work.",
     ["Tableau", "MS Office", "Linux", "Canva"]),
]

BASE_CSS = (
    ".in{animation:in 1s ease-out both}@keyframes in{from{opacity:0}}"
    ".rise{animation:rise .7s cubic-bezier(.2,.8,.2,1) both}@keyframes rise{from{opacity:0;transform:translateY(22px)}}"
    ".slide{animation:slide .8s cubic-bezier(.2,.8,.2,1) both}@keyframes slide{from{opacity:0;transform:translateX(-40px)}}"
    ".blink{animation:blink 1.1s steps(2) infinite}@keyframes blink{50%{opacity:0}}"
    ".shim{animation:shim 5s ease-in-out infinite}@keyframes shim{from{transform:translateX(-120px)}to{transform:translateX(1080px)}}"
)


# ---------------------------------------------------------------- data
def get(url):
    headers = {"User-Agent": "profile-studio"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def collect(now):
    api = "https://api.github.com"
    repos = [r for r in get(f"{api}/users/{USER}/repos?per_page=100") if not r["fork"] and r["name"] not in SKIP]
    since = (now - timedelta(days=371)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    commits, langs = [], {}
    for repo in repos:
        for lang, size in get(f"{api}/repos/{USER}/{repo['name']}/languages").items():
            langs[lang] = langs.get(lang, 0) + size
        for page in range(1, 11):
            batch = get(f"{api}/repos/{USER}/{repo['name']}/commits?author={USER}&since={since}&per_page=100&page={page}")
            for c in batch:
                when = datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00")).astimezone(IST)
                commits.append((when, repo["name"], c["commit"]["message"].splitlines()[0]))
            if len(batch) < 100:
                break
    commits.sort(reverse=True)
    try:
        w = get("https://api.open-meteo.com/v1/forecast?latitude=13.0827&longitude=80.2707"
                "&current=temperature_2m,weather_code,is_day")["current"]
    except Exception:  # weather is decoration: never fail the whole refresh over it
        w = {"temperature_2m": None, "weather_code": 1, "is_day": 6 <= now.hour < 18}
    return {
        "repos": len(repos),
        "info": {r["name"]: r for r in repos},
        "commits": commits,
        "langs": sorted((l for l in SHELF if l in langs), key=lambda l: -langs[l]),
        "temp": None if w["temperature_2m"] is None else round(w["temperature_2m"]),
        "code": w["weather_code"],
        "day": bool(w["is_day"]),
    }


def sky_kind(code):
    if code >= 95:
        return "Storm"
    if code >= 51:
        return "Rain"
    if code >= 45:
        return "Fog"
    return "Cloudy" if code >= 2 else "Clear"


# ---------------------------------------------------------------- drawing helpers
def box(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def text(x, y, value, size, fill, style=MONO, extra=""):
    return f'<text x="{x}" y="{y}" style="{style};font-size:{size}px" fill="{fill}" {extra}>{escape(value)}</text>'


def svg(w, h, label, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(label)}" shape-rendering="crispEdges">'
            f"<style>{BASE_CSS}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
            f"{body}</svg>\n")


def cyc(name, total, start, end, fade=.5):
    """Keyframes that fade an element in at `start`, out at `end` (seconds) of a `total`-second loop."""
    p = lambda s: f"{s / total * 100:.2f}%"
    return (f"@keyframes {name}{{0%,{p(start - fade)}{{opacity:0}}{p(start)},{p(end)}{{opacity:1}}"
            f"{p(end + fade)},100%{{opacity:0}}}}")


def callout(x, y, w, label, line, name, total, start, end):
    x1, y1, x2, y2 = line
    return (f'<g class="co" style="animation:{name} {total}s linear infinite">'
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{GOLD}" stroke-width="2" stroke-dasharray="4 3"/>'
            f'{box(x, y, w, 24, "#0b0e14")}{box(x, y, 4, 24, GOLD)}'
            f'{text(x + 14, y + 16, label, 12, IVORY)}</g>')


def chip_rows(items, width, size=14):
    rows, row, used = [], [], 0
    for item in items:
        w = len(item) * size * .6 + 26
        if row and used + w > width:
            rows.append(row)
            row, used = [], 0
        row.append((item, w))
        used += w + 10
    return rows + [row]


# ---------------------------------------------------------------- office scene
def office(d, now):
    kind = sky_kind(d["code"])
    day = d["day"]
    sky = ("#8fb8d8" if kind == "Clear" else "#8d9bab") if day else "#101a33"
    o = ['<g class="in">', box(0, 0, 960, 440, NAVY)]
    o += [box(x, 0, 2, 330, "#222b40") for x in range(24, 960, 48)]  # wall panelling
    o += [box(0, 330, 960, 110, "#3a281c")]
    o += [box(0, y, 960, 2, "#2e1f15") for y in range(352, 440, 26)]

    # window: sky, weather, skyline, a passing aircraft
    o.append('<clipPath id="win"><rect x="36" y="48" width="276" height="220"/></clipPath>')
    o += [box(28, 40, 292, 236, BRASS), box(36, 48, 276, 220, sky), '<g clip-path="url(#win)">']
    if kind == "Clear":
        o.append(f'<g class="sun">{box(252, 68, 28, 28, "#ffd873" if day else "#e8e4d4")}</g>')
    if not day and kind == "Clear":
        o += [box(x, y, 4, 4, "#e8e4d4", f'class="tw" style="animation-delay:{i % 5 * .6}s"')
              for i, (x, y) in enumerate([(60, 70), (104, 96), (150, 62), (196, 110), (228, 74), (292, 122)])]
    if kind != "Clear":
        for x, y in [(56, 70), (190, 92)]:
            o.append(f'<g class="drift">{box(x, y, 68, 16, "#c9d0da")}{box(x + 16, y - 10, 36, 12, "#c9d0da")}</g>')
    o.append(f'<g class="fly">{box(36, 104, 16, 3, "#f4f1e8")}{box(42, 101, 4, 9, "#f4f1e8")}'
             + box(36, 103, 3, 2, "#ff5a4d", 'class="blink"') + '</g>')
    for i, (x, h) in enumerate([(36, 70), (70, 112), (106, 86), (142, 138), (182, 96), (214, 124), (252, 78), (282, 104)]):
        o.append(box(x, 268 - h, 32, h, "#46566f" if day else "#1d2946"))
        for wy in range(268 - h + 10, 260, 18):
            for wx in (x + 6, x + 20):
                if (wx * 7 + wy * 3 + i) % 5 < 2:
                    o.append(box(wx, wy, 6, 8, "#ffd873", f'class="tw" style="animation-delay:{(wx + wy) % 9 * .5}s"'))
    if kind in ("Rain", "Storm"):
        for i in range(34):
            x, y = 40 + i * 47 % 270, 20 + i * 61 % 220
            o.append(box(x, y, 2, 10, "#cfe4f5", f'class="rain" style="animation-delay:-{i % 7 * .13:.2f}s"'))
    if kind == "Storm":
        o.append(box(36, 48, 276, 220, "#fff", 'class="flash"'))
    if kind == "Fog":
        o.append(box(36, 150, 276, 118, "#d5dbe2", 'opacity=".55"'))
    o += ["</g>", box(171, 48, 6, 220, BRASS), box(20, 276, 308, 10, "#8a6a3f")]
    wx = f"{d['temp']}°C  {kind.upper()}" if d["temp"] is not None else "WEATHER OFFLINE"
    o.append(text(174, 308, f"CHENNAI  {wx}", 15, "#e9e2d0", MONO, MID))

    # brass nameplate drops in
    o.append(f'<g class="drop">{box(356, 30, 300, 54, BRASS)}{box(362, 36, 288, 42, "#141a28")}'
             + text(506, 66, NAME, 25, GOLD, SERIF, MID + ' letter-spacing="2"') + '</g>')

    # bookshelf: one binder per language, each slides up in turn
    o += [box(696, 40, 236, 250, "#4a3323"), box(704, 48, 220, 234, "#2b1d14")]
    o += [box(704, y, 220, 8, "#6b4a30") for y in (160, 274)]
    for i, lang in enumerate(d["langs"][:5]):
        x = 714 + i * 42
        o.append(f'<g class="rise" style="animation-delay:{.7 + i * .15:.2f}s">'
                 f'{box(x, 62, 34, 98, SPINES[i])}{box(x, 74, 34, 4, "#e9e2d0")}{box(x, 144, 34, 4, "#e9e2d0")}'
                 + text(0, 0, lang, 11, "#fdf8ea", MONO, MID + ' transform="translate(%d 111) rotate(-90)"' % (x + 21)) + '</g>')
    o += [box(716, 184, 96, 72, BRASS), box(722, 190, 84, 60, IVORY),
          text(764, 214, "PGDM", 16, NAVY, SERIF, 'text-anchor="middle"'),
          text(764, 234, "'27", 14, NAVY, SERIF, 'text-anchor="middle"'),
          box(752, 240, 24, 4, "#7d2e36")]
    o += [box(852, 196, 40, 30, GOLD), box(840, 202, 12, 14, GOLD), box(892, 202, 12, 14, GOLD),
          box(866, 226, 12, 22, BRASS), box(850, 248, 44, 12, "#6b4a30")]

    # executive chair that gently swivels
    o.append(f'<g class="sway">{box(766, 312, 72, 74, "#2a1518")}{box(774, 320, 56, 58, "#4a2228")}'
             f'{box(786, 298, 32, 16, "#2a1518")}{box(756, 374, 92, 14, "#4a2228")}</g>')
    o += [box(798, 388, 8, 22, "#8d949e"), box(774, 408, 56, 6, "#8d949e")]

    # monitor: glow, scanline, scrolling commits, live status bar
    o += [box(344, 96, 324, 196, "#35557a", 'class="glow"'),
          box(356, 108, 300, 172, "#0b0e14"), box(364, 116, 284, 156, "#0f1a24"),
          box(496, 280, 20, 36, "#8d949e"), box(466, 310, 80, 8, "#8d949e")]
    o.append('<clipPath id="scr"><rect x="364" y="138" width="284" height="116"/></clipPath>')
    o += [box(364, 116, 284, 20, "#22344a"), text(372, 130, "ACTIVITY BRIEF  ·  LATEST COMMITS", 11, GOLD)]
    lines = [f"{w:%d %b}  {m}"[:39] for w, _, m in d["commits"][:10]] or ["No public commits this year"]
    step = 18
    o.append('<g clip-path="url(#scr)"><g class="scroll">')
    o += [text(372, 154 + i * step, s, 11, MINT) for i, s in enumerate(lines * 2)]
    o.append('</g>' + box(364, 138, 284, 2, MINT, 'class="scan"') + '</g>')
    o += [box(364, 254, 284, 18, "#0b141c"), box(372, 260, 6, 6, MINT, 'class="blink"'),
          text(386, 268, f"LIVE  ·  synced {now:%H:%M} IST", 10, MINT)]

    # walnut desk
    o += [box(300, 318, 420, 18, "#8a5a35"), box(300, 336, 420, 8, "#5e3b22"),
          box(320, 344, 118, 66, "#6e4529"), box(582, 344, 118, 66, "#6e4529"),
          box(366, 372, 26, 4, GOLD), box(628, 372, 26, 4, GOLD)]
    o += [box(332, 312, 74, 6, "#b9c0ca"), box(344, 290, 52, 22, "#8d949e")]  # laptop
    o += [box(600, 294, 26, 24, IVORY), box(626, 300, 8, 10, IVORY)]  # coffee
    o += [box(606 + i * 8, 282, 3, 10, "#cfd6e0", f'class="steam" style="animation-delay:{i * .7}s"') for i in range(3)]
    o += [box(690, 314, 30, 6, BRASS), box(703, 262, 4, 52, BRASS), box(676, 252, 42, 14, "#2f5d50"),
          '<polygon points="676,266 718,266 720,318 660,318" fill="#ffd873" class="beam"/>']
    o += [box(664 + i * 7 % 50, 280 + i * 11 % 34, 2, 2, "#ffe9a8", f'class="mote" style="animation-delay:{i * .8}s"')
          for i in range(7)]
    # plant (sways) and briefcase
    o.append(f'<g class="leaf">{box(42, 318, 6, 56, "#3f7a52")}'
             + "".join(box(x, y, 24, 12, "#4f9466") for x, y in [(20, 330), (48, 318), (22, 352), (46, 346), (34, 304)])
             + "</g>" + box(22, 372, 46, 38, "#9a5b3c"))
    o += [box(204, 378, 76, 44, "#5a3a22"), box(226, 368, 32, 12, "#3b2616"), box(236, 396, 12, 8, GOLD)]

    # live badge, timestamp
    o += [box(786, 8, 150, 22, "#0b0e14"), box(794, 16, 6, 6, MINT, 'class="blink"'),
          text(808, 24, "LIVE DATA", 11, MINT)]
    o.append(text(944, 428, f"Updated {now:%d %b %Y, %H:%M} IST", 11, MUTED, MONO, 'text-anchor="end"'))

    # captions that take turns explaining the scene
    total = 18
    o.append(callout(84, 330, 232, "WINDOW  ·  live Chennai weather", (174, 312, 174, 330), "c1", total, 1.5, 5.5))
    o.append(callout(330, 414, 262, "MONITOR  ·  my latest commits", (510, 414, 510, 318), "c2", total, 7.5, 11.5))
    o.append(callout(690, 292, 242, "SHELF  ·  languages I build in", (816, 290, 816, 292), "c3", total, 13.5, 17))
    o.append("</g>")

    css = (f".scroll{{animation:scroll {len(lines) * 2}s linear infinite}}"
           f"@keyframes scroll{{to{{transform:translateY(-{len(lines) * step}px)}}}}"
           ".co{opacity:0}" + cyc("c1", total, 1.5, 5.5) + cyc("c2", total, 7.5, 11.5) + cyc("c3", total, 13.5, 17)
           + ".drop{animation:drop .9s cubic-bezier(.2,.8,.2,1) .3s both}@keyframes drop{from{opacity:0;transform:translateY(-36px)}}"
           ".tw{animation:tw 4s steps(2) infinite}@keyframes tw{50%{opacity:.25}}"
           ".rain{animation:rain .9s linear infinite}@keyframes rain{to{transform:translate(-12px,60px)}}"
           ".drift{animation:drift 14s ease-in-out infinite alternate}@keyframes drift{to{transform:translateX(34px)}}"
           ".fly{animation:fly 22s linear infinite}@keyframes fly{from{transform:translateX(-60px)}to{transform:translateX(340px)}}"
           ".sun{transform-box:fill-box;transform-origin:center;animation:sun 4s ease-in-out infinite alternate}"
           "@keyframes sun{to{transform:scale(1.18)}}"
           ".flash{opacity:0;animation:flash 7s infinite}@keyframes flash{3%{opacity:.6}6%{opacity:0}}"
           ".steam{animation:steam 2.1s linear infinite}@keyframes steam{from{opacity:.9}to{transform:translateY(-16px);opacity:0}}"
           ".glow{opacity:.1;animation:glow 4s ease-in-out infinite alternate}@keyframes glow{to{opacity:.22}}"
           ".scan{opacity:.12;animation:scan 3.6s linear infinite}@keyframes scan{to{transform:translateY(114px)}}"
           ".beam{opacity:.13;animation:beam 5s ease-in-out infinite alternate}@keyframes beam{to{opacity:.22}}"
           ".mote{animation:mote 5s linear infinite}@keyframes mote{from{opacity:0}30%{opacity:.9}to{opacity:0;transform:translateY(-34px)}}"
           ".sway{transform-box:fill-box;transform-origin:50% 100%;animation:sway 7s ease-in-out infinite alternate}"
           "@keyframes sway{to{transform:rotate(2.5deg)}}"
           ".leaf{transform-box:fill-box;transform-origin:50% 100%;animation:leaf 5s ease-in-out infinite alternate}"
           "@keyframes leaf{to{transform:rotate(3deg)}}")
    label = (f"Animated pixel-art executive office. Chennai weather: {wx.lower()}. "
             "The monitor lists my latest commits and the shelf holds one binder per language.")
    return svg(960, 440, label, css, "".join(o))


# ---------------------------------------------------------------- about summary
def summary():
    lines = ["PGDM Candidate '27 · Great Lakes, Chennai", "Ex-Data Scientist · L&T Realty · 5+ internships",
             "Bridging business strategy with AI & data science", "Exploring Agentic AI, Product & Operations"]
    total = 20
    o = [box(0, 0, 960, 230, NAVY), box(32, 20, 600, 190, "#0b0e14"), box(32, 20, 600, 26, PANEL)]
    o += [box(46 + i * 18, 29, 8, 8, c) for i, c in enumerate(("#7d2e36", BRASS, "#2f5d50"))]
    o.append(text(108, 38, "executive-summary.txt", 12, MUTED))
    css = ""
    for i, line in enumerate(lines):
        y, n = 84 + i * 36, len(line)
        start = 1 + i * 2.6
        o.append(box(52, y - 14, 8, 8, GOLD, 'class="rise" style="animation-delay:%.1fs"' % (.3 + i * .2)))
        o.append(f'<clipPath id="t{i}"><rect class="type{i}" x="72" y="{y - 18}" width="{n * 9 + 4}" height="26"/></clipPath>')
        o.append(f'<g clip-path="url(#t{i})">' + text(72, y, line, 15, IVORY, MONO, 'textLength="%d" lengthAdjust="spacing"' % (n * 9)) + '</g>')
        p = lambda s: f"{s / total * 100:.2f}%"
        css += (f".type{i}{{transform-box:fill-box;transform-origin:0 50%;animation:ty{i} {total}s steps({n}) infinite}}"
                f"@keyframes ty{i}{{0%,{p(start)}{{transform:scaleX(0)}}{p(start + 2)},{p(total - 2)}{{transform:scaleX(1)}}100%{{transform:scaleX(0)}}}}")
    o.append(f'<g class="co" style="animation:cur {total}s linear infinite">'
             + box(72 + len(lines[-1]) * 9 + 6, 84 + 3 * 36 - 14, 9, 18, GOLD, 'class="blink"') + '</g>')
    css += ".co{opacity:0}" + cyc("cur", total, 1 + 3 * 2.6 + 2, total - 2)
    # right: strategy x AI orbit
    cx, cy = 790, 115
    o += [f'<circle cx="{cx}" cy="{cy}" r="84" fill="none" stroke="{MUTED}" stroke-width="2" stroke-dasharray="3 9" opacity=".5">'
          f'<animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="30s" repeatCount="indefinite"/></circle>',
          f'<circle cx="{cx}" cy="{cy}" r="52" fill="none" stroke="{BRASS}" stroke-width="2" stroke-dasharray="8 6">'
          f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="18s" repeatCount="indefinite"/></circle>',
          f'<g><rect x="{cx - 5}" y="{cy - 90}" width="10" height="10" fill="{MINT}"/>'
          f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="12s" repeatCount="indefinite"/></g>',
          f'<g><rect x="{cx - 4}" y="{cy - 56}" width="8" height="8" fill="{GOLD}"/>'
          f'<animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="8s" repeatCount="indefinite"/></g>',
          text(cx, cy - 4, "STRATEGY", 14, GOLD, SERIF, MID),
          text(cx, cy + 16, "× AI & DATA", 12, IVORY, MONO, MID)]
    return svg(960, 230, "Executive summary: PGDM candidate 2027, ex-data scientist, bridging business strategy with AI and data science.",
               css, "".join(o))


# ---------------------------------------------------------------- capabilities
def capabilities():
    o, css = [box(0, 0, 960, 330, NAVY)], ""
    for i, (title, blurb, items) in enumerate(CAPS):
        x = 32 + i * 308
        o.append(f'<clipPath id="k{i}"><rect x="{x}" y="20" width="296" height="290"/></clipPath>')
        card = [box(x, 20, 296, 290, PANEL), box(x, 20, 296, 3, BRASS),
                f'<g clip-path="url(#k{i})">' + box(x, 20, 90, 3, GOLD, 'style="animation:sh%d 4s ease-in-out %.1fs infinite"' % (i, i * 1.3)) + '</g>',
                text(x + 18, 58, title, 22, GOLD, SERIF)]
        for j, ln in enumerate(textwrap.wrap(blurb, 34)):
            card.append(text(x + 18, 86 + j * 18, ln, 12, MUTED))
        y = 160
        k = 0
        for row in chip_rows(items, 262):
            cx = x + 18
            for label, w in row:
                card.append(f'<g class="rise" style="animation-delay:{.7 + i * .15 + k * .12:.2f}s">'
                            f'{box(cx, y, w, 32, "#0b0e14")}{box(cx, y, 3, 32, BRASS)}{text(cx + 14, y + 21, label, 14, IVORY)}</g>')
                cx += w + 10
                k += 1
            y += 42
        o.append(f'<g class="rise" style="animation-delay:{i * .2:.1f}s">{"".join(card)}</g>')
        css += f"@keyframes sh{i}{{from{{transform:translateX(-100px)}}to{{transform:translateX(300px)}}}}"
    return svg(960, 330, "Capabilities: AI and automation, languages, data and productivity tools.", css, "".join(o))


# ---------------------------------------------------------------- project cards
def project_card(p, d):
    info = d["info"].get(p["repo"], {})
    n_commits = sum(1 for c in d["commits"] if c[1] == p["repo"])
    pushed = info.get("pushed_at", "")[:10]
    pushed = datetime.fromisoformat(pushed).strftime("%d %b %Y") if pushed else "n/a"
    steps, n = p["steps"], len(p["steps"])
    total = n * 1.2 + 1.2
    o = [box(0, 0, 960, 270, NAVY), f'<g class="slide">{box(16, 10, 928, 250, PANEL)}{box(16, 10, 6, 250, BRASS)}',
         '<clipPath id="top"><rect x="16" y="10" width="928" height="3"/></clipPath>',
         '<g clip-path="url(#top)">' + box(16, 10, 120, 3, GOLD, 'class="shim"') + '</g>',
         text(44, 44, p["kicker"], 12, GOLD), text(44, 82, p["title"], 32, IVORY, SERIF),
         text(928, 44, p["stack"], 13, MINT, MONO, 'text-anchor="end"')]
    for j, ln in enumerate(textwrap.wrap(p["why"], 104)):
        o.append(text(44, 112 + j * 19, ln, 13, MUTED))
    gap = 10
    nw = (872 - gap * (n - 1)) / n
    css = ""
    for i, label in enumerate(steps):
        x = 44 + i * (nw + gap)
        o += [box(x, 168, nw, 44, "#0b0e14"), text(x + 10, 186, f"{i + 1:02d}", 11, BRASS),
              text(x + 10, 203, label, 12, IVORY),
              box(x, 168, nw, 44, GOLD, f'class="lit" style="animation:l{i} {total}s linear infinite"')]
        a, b = i * 1.2, i * 1.2 + 1.2
        pct = lambda s: f"{s / total * 100:.2f}%"
        css += f"@keyframes l{i}{{0%,{pct(a)}{{opacity:0}}{pct(a + .25)},{pct(b - .1)}{{opacity:.28}}{pct(b + .2)},100%{{opacity:0}}}}"
        if i < n - 1:
            o.append(box(x + nw, 189, gap, 2, BRASS))
    o += [text(44, 242, f"● {info.get('language') or 'n/a'}", 12, MINT), text(200, 242, f"Updated {pushed}", 12, MUTED),
          text(400, 242, f"{n_commits} commits in 12 months", 12, MUTED),
          text(928, 242, "github.com/Hello-Nitish/" + p["repo"], 12, GOLD, MONO, 'text-anchor="end"'), "</g>"]
    return svg(960, 270, f"{p['title']}: {p['kicker'].lower()}. Steps: {', '.join(steps)}.", css + ".lit{opacity:0}", "".join(o))


# ---------------------------------------------------------------- activity report
def report(d, now):
    per_day = {}
    for when, _, _ in d["commits"]:
        per_day[when.date()] = per_day.get(when.date(), 0) + 1
    today = now.date()
    year = {day: n for day, n in per_day.items() if (today - day).days < 365}
    best = run = 0
    for i in range(365, -1, -1):
        run = run + 1 if (today - timedelta(days=i)) in year else 0
        best = max(best, run)
    last = max(year) if year else None
    kpis = [(str(sum(year.values())), "COMMITS", "in the last 12 months"), (str(len(year)), "ACTIVE DAYS", "days with at least one commit"),
            (str(best), "BEST STREAK", "consecutive days"), (last.strftime("%d %b") if last else "n/a", "LAST COMMIT", "most recent public activity")]
    o = [box(0, 0, 960, 360, NAVY), box(0, 0, 960, 4, BRASS),
         text(32, 42, "Performance report", 24, IVORY, SERIF),
         text(928, 42, "public repositories only", 12, MUTED, MONO, 'text-anchor="end"')]
    for i, (value, label, sub) in enumerate(kpis):
        x = 32 + i * 230
        o.append(f'<g class="rise" style="animation-delay:{i * .15:.2f}s">{box(x, 60, 206, 92, PANEL)}{box(x, 60, 4, 92, BRASS)}'
                 f'{text(x + 20, 104, value, 38, GOLD, SERIF)}{text(x + 20, 126, label, 12, IVORY)}{text(x + 20, 142, sub, 10, MUTED)}</g>')
    start = today - timedelta(days=today.weekday() + 1 + 52 * 7)  # a Sunday, 53 columns
    cols = {}
    for i in range((today - start).days + 1):
        day = start + timedelta(days=i)
        n = year.get(day, 0)
        fill = "#2a344c" if not n else "#6d5c39" if n < 3 else "#a88a4e" if n < 8 else GOLD
        cols.setdefault(i // 7, []).append(box(32 + i // 7 * 17, 200 + i % 7 * 14, 12, 10, fill))
    prev = None
    for c, cells in cols.items():
        first = start + timedelta(days=c * 7)
        if first.month != prev:
            o.append(text(32 + c * 17, 192, first.strftime("%b"), 10, MUTED))
            prev = first.month
        o.append(f'<g class="col" style="animation-delay:{1 + c * .035:.2f}s">{"".join(cells)}</g>')
    o.append(box(32, 200, 2, 98, GOLD, 'class="sweep" opacity=".0"'))
    o += [text(32, 328, "Each square is one day. The brighter the square, the more commits that day.", 12, MUTED),
          text(804, 345, "Less", 11, MUTED, MONO, 'text-anchor="end"'), text(902, 345, "More", 11, MUTED)]
    for i, c in enumerate(("#2a344c", "#6d5c39", "#a88a4e", GOLD)):
        o.append(box(814 + i * 20, 336, 14, 10, c))
    o.append(text(32, 346, "Counts public commits only. Private and academic work is not included.", 11, MUTED))
    label = "Performance report: " + ", ".join(f"{v} {l.lower()}" for v, l, _ in kpis)
    css = (".col{animation:col .5s ease-out both}@keyframes col{from{opacity:0;transform:translateY(8px)}}"
           ".sweep{animation:sweep 6s linear 3s infinite}@keyframes sweep{0%{opacity:.0;transform:translateX(0)}5%{opacity:.5}"
           "95%{opacity:.5}100%{opacity:0;transform:translateX(900px)}}")
    return svg(960, 360, label, css, "".join(o))


if __name__ == "__main__":
    now = datetime.now(IST)
    data = collect(now)
    OUT.mkdir(exist_ok=True)
    files = {"office.svg": office(data, now), "summary.svg": summary(), "capabilities.svg": capabilities(),
             "report.svg": report(data, now)}
    files.update({f"project-{p['slug']}.svg": project_card(p, data) for p in PROJECTS})
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
    print(f"{len(data['commits'])} commits, {data['repos']} repos, {data['langs']}, "
          f"{data['temp']}C {sky_kind(data['code'])}, wrote {len(files)} images")
