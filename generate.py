"""Executive Studio: builds office.svg and report.svg from public GitHub data and Chennai weather.

Stdlib only. GITHUB_TOKEN is optional (raises the API rate limit).
"""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = "Hello-Nitish"
NAME = "NITISH KUMAR"
SKIP = {"Atlantor", USER}  # not showcased
SHELF = ["Python", "Go", "HTML", "CSS", "JavaScript"]  # only the languages the profile claims
SPINES = ["#c9a45c", "#7d2e36", "#2f5d50", "#35557a", "#8a6a3f"]
IST = timezone(timedelta(hours=5, minutes=30))
OUT = Path(__file__).parent / "assets"
MONO = "font-family:'Courier New',monospace;font-weight:700"
SERIF = "font-family:Georgia,'Times New Roman',serif"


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
    w = get("https://api.open-meteo.com/v1/forecast?latitude=13.0827&longitude=80.2707"
            "&current=temperature_2m,weather_code,is_day")["current"]
    return {
        "repos": len(repos),
        "commits": commits,
        "langs": sorted((l for l in SHELF if l in langs), key=lambda l: -langs[l]),
        "temp": round(w["temperature_2m"]),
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


def box(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def text(x, y, value, size, fill, style=MONO, extra=""):
    return f'<text x="{x}" y="{y}" style="{style};font-size:{size}px" fill="{fill}" {extra}>{escape(value)}</text>'


def svg(w, h, label, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(label)}" shape-rendering="crispEdges">'
            f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
            f"{body}</svg>\n")


def office(d, now):
    kind = sky_kind(d["code"])
    day = d["day"]
    sky = ("#8fb8d8" if kind == "Clear" else "#8d9bab") if day else "#101a33"
    o = [box(0, 0, 960, 440, "#1b2233")]
    o += [box(x, 0, 2, 330, "#222b40") for x in range(24, 960, 48)]  # wall panelling
    o += [box(0, 330, 960, 110, "#3a281c")]
    o += [box(0, y, 960, 2, "#2e1f15") for y in range(352, 440, 26)]

    # window: sky, weather, skyline
    o.append('<clipPath id="win"><rect x="36" y="48" width="276" height="220"/></clipPath>')
    o += [box(28, 40, 292, 236, "#b08d57"), box(36, 48, 276, 220, sky), '<g clip-path="url(#win)">']
    if kind == "Clear":
        o.append(box(252, 68, 28, 28, "#ffd873" if day else "#e8e4d4"))
    if not day and kind == "Clear":
        o += [box(x, y, 4, 4, "#e8e4d4", f'class="tw" style="animation-delay:{i % 5 * .6}s"')
              for i, (x, y) in enumerate([(60, 70), (104, 96), (150, 62), (196, 110), (228, 74), (292, 122)])]
    if kind != "Clear":
        for x, y in [(56, 70), (190, 92)]:
            o.append(f'<g class="drift">{box(x, y, 68, 16, "#c9d0da")}{box(x + 16, y - 10, 36, 12, "#c9d0da")}</g>')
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
    o += ["</g>", box(171, 48, 6, 220, "#b08d57"), box(20, 276, 308, 10, "#8a6a3f")]
    o.append(text(174, 308, f"CHENNAI  {d['temp']}°C  {kind.upper()}", 15, "#e9e2d0", MONO, 'text-anchor="middle"'))

    # brass nameplate
    o += [box(356, 30, 300, 54, "#b08d57"), box(362, 36, 288, 42, "#141a28"),
          text(506, 66, NAME, 26, "#e7c983", SERIF, 'text-anchor="middle" letter-spacing="3"')]

    # bookshelf: one binder per language
    o += [box(696, 40, 236, 250, "#4a3323"), box(704, 48, 220, 234, "#2b1d14")]
    o += [box(704, y, 220, 8, "#6b4a30") for y in (160, 274)]
    for i, lang in enumerate(d["langs"][:5]):
        x = 714 + i * 42
        o += [box(x, 62, 34, 98, SPINES[i]), box(x, 74, 34, 4, "#e9e2d0"), box(x, 144, 34, 4, "#e9e2d0"),
              text(0, 0, lang, 11, "#fdf8ea", MONO,
                   f'text-anchor="middle" transform="translate({x + 21} 111) rotate(-90)"')]
    # framed diploma and a trophy
    o += [box(716, 184, 96, 72, "#b08d57"), box(722, 190, 84, 60, "#f1ead8"),
          text(764, 214, "PGDM", 16, "#1b2233", SERIF, 'text-anchor="middle"'),
          text(764, 234, "'27", 14, "#1b2233", SERIF, 'text-anchor="middle"'),
          box(752, 240, 24, 4, "#7d2e36")]
    o += [box(852, 196, 40, 30, "#e7c983"), box(840, 202, 12, 14, "#e7c983"), box(892, 202, 12, 14, "#e7c983"),
          box(866, 226, 12, 22, "#b08d57"), box(850, 248, 44, 12, "#6b4a30")]

    # executive chair
    o += [box(766, 312, 72, 74, "#2a1518"), box(774, 320, 56, 58, "#4a2228"), box(786, 298, 32, 16, "#2a1518"),
          box(756, 374, 92, 14, "#4a2228"), box(798, 388, 8, 22, "#8d949e"), box(774, 408, 56, 6, "#8d949e")]

    # monitor with the latest commits scrolling
    o += [box(356, 108, 300, 172, "#0b0e14"), box(364, 116, 284, 156, "#0f1a24"),
          box(496, 280, 20, 36, "#8d949e"), box(466, 310, 80, 8, "#8d949e")]
    o.append('<clipPath id="scr"><rect x="364" y="138" width="284" height="134"/></clipPath>')
    o += [box(364, 116, 284, 20, "#22344a"), text(372, 130, "ACTIVITY BRIEF", 11, "#e7c983")]
    lines = [f"{w:%d %b}  {m}"[:39] for w, _, m in d["commits"][:10]] or ["No public commits this year"]
    step = 18
    loop = lines * 2
    o.append('<g clip-path="url(#scr)"><g class="scroll">')
    o += [text(372, 154 + i * step, s, 11, "#9fe0c0") for i, s in enumerate(loop)]
    o.append("</g></g>")

    # walnut desk
    o += [box(300, 318, 420, 18, "#8a5a35"), box(300, 336, 420, 8, "#5e3b22"),
          box(320, 344, 118, 66, "#6e4529"), box(582, 344, 118, 66, "#6e4529"),
          box(366, 372, 26, 4, "#e7c983"), box(628, 372, 26, 4, "#e7c983")]
    # laptop, coffee with steam, desk lamp
    o += [box(332, 312, 74, 6, "#b9c0ca"), box(344, 290, 52, 22, "#8d949e")]
    o += [box(600, 294, 26, 24, "#f1ead8"), box(626, 300, 8, 10, "#f1ead8")]
    o += [box(606 + i * 8, 282, 3, 10, "#cfd6e0", f'class="steam" style="animation-delay:{i * .7}s"') for i in range(3)]
    o += [box(690, 314, 30, 6, "#b08d57"), box(703, 262, 4, 52, "#b08d57"), box(676, 252, 42, 14, "#2f5d50"),
          '<polygon points="676,266 718,266 720,318 660,318" fill="#ffd873" opacity=".13"/>']
    # plant and briefcase
    o += [box(22, 372, 46, 38, "#9a5b3c"), box(42, 318, 6, 56, "#3f7a52")]
    o += [box(x, y, 24, 12, "#4f9466") for x, y in [(20, 330), (48, 318), (22, 352), (46, 346), (34, 304)]]
    o += [box(204, 378, 76, 44, "#5a3a22"), box(226, 368, 32, 12, "#3b2616"), box(236, 396, 12, 8, "#e7c983")]

    o.append(text(944, 428, f"Updated {now:%d %b %Y, %H:%M} IST", 11, "#b9a98d", MONO, 'text-anchor="end"'))

    css = (f".scroll{{animation:scroll {len(lines) * 2}s linear infinite}}"
           f"@keyframes scroll{{to{{transform:translateY(-{len(lines) * step}px)}}}}"
           ".tw{animation:tw 4s steps(2) infinite}@keyframes tw{50%{opacity:.25}}"
           ".rain{animation:rain .9s linear infinite}@keyframes rain{to{transform:translate(-12px,60px)}}"
           ".drift{animation:drift 14s ease-in-out infinite alternate}@keyframes drift{to{transform:translateX(34px)}}"
           ".flash{opacity:0;animation:flash 7s infinite}@keyframes flash{3%{opacity:.6}6%{opacity:0}}"
           ".steam{animation:steam 2.1s linear infinite}@keyframes steam{from{opacity:.9}to{transform:translateY(-16px);opacity:0}}")
    label = f"Pixel-art executive office. Chennai weather {d['temp']} degrees, {kind}. Recent commits on the monitor."
    return svg(960, 440, label, css, "".join(o))


def report(d, now):
    per_day = {}
    for when, _, _ in d["commits"]:
        per_day[when.date()] = per_day.get(when.date(), 0) + 1
    today = now.date()
    year = {day: n for day, n in per_day.items() if (today - day).days < 365}
    kpis = [(str(sum(year.values())), "COMMITS, 12 MONTHS"), (str(len(year)), "ACTIVE DAYS"),
            (str(d["repos"]), "PUBLIC PROJECTS"), (str(len(d["langs"])), "CORE LANGUAGES")]
    o = [box(0, 0, 960, 250, "#1b2233"), box(0, 0, 960, 4, "#b08d57"),
         text(32, 40, "Performance report", 22, "#f1ead8", SERIF),
         text(928, 40, "Public repositories only", 12, "#b9a98d", MONO, 'text-anchor="end"')]
    for i, (value, label) in enumerate(kpis):
        x = 32 + i * 230
        o += [box(x, 58, 206, 66, "#232c42"), box(x, 58, 3, 66, "#b08d57"),
              text(x + 16, 94, value, 28, "#e7c983", SERIF), text(x + 16, 114, label, 11, "#b9a98d")]
    start = today - timedelta(days=today.weekday() + 1 + 52 * 7)  # a Sunday, 53 columns
    for i in range((today - start).days + 1):
        n = year.get(start + timedelta(days=i), 0)
        fill = "#2a344c" if not n else "#6d5c39" if n < 3 else "#a88a4e" if n < 8 else "#e7c983"
        o.append(box(32 + i // 7 * 17, 138 + i % 7 * 14, 12, 10, fill))
    label = "Performance report: " + ", ".join(f"{v} {l.lower()}" for v, l in kpis)
    return svg(960, 250, label, "", "".join(o))


if __name__ == "__main__":
    now = datetime.now(IST)
    data = collect(now)
    OUT.mkdir(exist_ok=True)
    (OUT / "office.svg").write_text(office(data, now), encoding="utf-8")
    (OUT / "report.svg").write_text(report(data, now), encoding="utf-8")
    print(f"{len(data['commits'])} commits, {data['repos']} repos, {data['langs']}, "
          f"{data['temp']}C {sky_kind(data['code'])}")
