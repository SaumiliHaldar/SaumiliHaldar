#!/usr/bin/env python3
"""Builds README.md and its animated cards. Standard library only.

Your words and links:  profile.json
Your pixel portrait:   data/portrait.json (one letter per square, "." is transparent)
Stack icons:           data/icons.json
Colours:               THEMES, below
Contribution data:     fetched from GitHub with --fetch (the workflow does this every 15 minutes)
"""
import datetime as dt, json, os, random, sys, urllib.request
from xml.sax.saxutils import escape

os.chdir(os.path.dirname(os.path.abspath(__file__)))
ME = json.load(open("profile.json", encoding="utf-8"))
W = 660
THEMES = {  # ramp is GitHub's own contribution scale; lift and cap keep the portrait clear of the page colour
    "dark": dict(ink="#F0F6FC", soft="#9198A1", line="#30363D", accent="#3FB950", glint="#FFFFFF", lift=50, cap=250,
                 ramp=["#151B23", "#033A16", "#196C2E", "#2EA043", "#56D364"]),
    "light": dict(ink="#1F2328", soft="#59636E", line="#D1D9E0", accent="#1A7F37", glint="#FFFFFF", lift=16, cap=234,
                  ramp=["#EFF2F5", "#ACEEBB", "#4AC26B", "#2DA44E", "#116329"]),
}
FONT5 = {"S": "01111 10000 10000 01110 00001 00001 11110", "A": "01110 10001 10001 11111 10001 10001 10001",
         "U": "10001 10001 10001 10001 10001 10001 01110", "M": "10001 11011 10101 10101 10001 10001 10001",
         "I": "111 010 010 010 010 010 111", "L": "10000 10000 10000 10000 10000 10000 11111",
         "H": "10001 10001 10001 11111 10001 10001 10001", "D": "11110 10001 10001 10001 10001 10001 11110",
         "R": "11110 10001 10001 11110 10100 10010 10001"}

CSS = """text{font-family:ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace}
.pop{animation:pop .5s cubic-bezier(.2,1.5,.4,1) both;transform-box:fill-box;transform-origin:center}
@keyframes pop{0%{opacity:0;transform:scale(0)}}
.up{animation:up .7s cubic-bezier(.2,.8,.2,1) both}@keyframes up{0%{opacity:0;transform:translateY(10px)}}
"""
CALM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.fx{display:none}}"


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") or "0"


def sq(x, y, s, fill, cls="", delay=0, extra=""):
    c = f' class="{cls}" style="animation-delay:{f(delay)}s{extra}"' if cls else ""
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(s)}" height="{f(s)}" rx="{f(s * .2)}" fill="{fill}"{c}/>'


def wave(x):
    """Every loop lasts 6s and starts here, so one wave crosses all cards left to right in 2s."""
    return 4 + x / W * 2


def text(x, y, s, size, fill, weight=400, anchor="start"):
    n = len(s) * size * .605
    left = x - n if anchor == "end" else x - n / 2 if anchor == "middle" else x
    assert left >= 0 and left + n <= W, f"too long for its line, shorten it in profile.json: {s!r}"
    return f'<text x="{f(x)}" y="{f(y)}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'


def up(delay, *parts):
    return f'<g class="up" style="animation-delay:{f(delay)}s">{"".join(parts)}</g>'


def svg(h, label, body, css="", w=W):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label, {chr(34): "&quot;"})}">'
            f"<style>{CSS}{css}{CALM}</style>{''.join(body)}</svg>\n")


def heading(t, s, note=""):
    return [f'<path d="M0 .5H{W}" stroke="{t["line"]}"/>', text(2, 32, s, 14, t["accent"], 700),
            text(W - 2, 32, note, 12, t["soft"], anchor="end") if note else ""]


def tone(c, t):
    """Real photo colours. Only near-black and near-white shift, so neither melts into the page."""
    rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    lum = .3 * rgb[0] + .59 * rgb[1] + .11 * rgb[2]
    add = t["lift"] * max(0, 1 - lum / 105)
    return "#" + "".join(f"{round(min(t['cap'], v + add)):02x}" for v in rgb)


def hero(t, _):
    art, rnd = json.load(open("data/portrait.json")), random.Random(4)
    rows, n = art["rows"], len(art["rows"])
    size, bands, out = 222, 23, []
    css = (".d{animation:d .9s cubic-bezier(.25,.9,.3,1) both}@keyframes d{0%{opacity:0;transform:translateY(-46px)}25%{opacity:1}}"
           f".d path{{animation:t 1.5s ease-in both;animation-delay:inherit}}@keyframes t{{0%,45%{{fill:{t['ramp'][3]}}}}}"
           ".tw{animation:tw 6s ease-in-out infinite}@keyframes tw{0%,16%,100%{opacity:1}8%{opacity:.35}}"
           ".s1{animation:s1 6s linear 4s infinite both}@keyframes s1{0%{transform:translateX(-120px)}23%,100%{transform:translateX(330px)}}"
           ".s2{animation:s2 6s linear 4.5s infinite both}@keyframes s2{0%{transform:translateX(0)}32%,100%{transform:translateX(640px)}}")
    # squares rain down and stack from the bottom up, arriving green and warming into real colour
    groups, spans = {}, ""
    for y, row in enumerate(rows):
        run = None
        for x, ch in enumerate(row + "."):
            if ch != ".":
                run = x if run is None else run
                groups.setdefault((y * bands // n, rnd.randrange(2)), {}).setdefault(ch, []).append(f"M{x} {y}h.94v.94h-.94z")
            elif run is not None:
                spans += f"M{run} {y}H{x}v1H{run}z"
                run = None
    fit = f"translate(4 6) scale({size / n:.4f})"
    out.append(f'<clipPath id="face"><path transform="{fit}" d="{spans}"/></clipPath><g transform="{fit}">')
    for (b, half), chars in sorted(groups.items(), reverse=True):
        delay = (bands - 1 - b) * .085 + half * .16
        out.append(f'<g class="d" style="animation-delay:{f(delay)}s">' + "".join(
            f'<path fill="{tone(art["palette"][c], t)}" d="{"".join(d)}"/>' for c, d in sorted(chars.items())) + "</g>")
    out.append("</g>")
    grad = "".join(f'<stop offset="{o}" stop-color="{t["glint"]}" stop-opacity="{a}"/>' for o, a in ((0, 0), (.5, .42), (1, 0)))
    out.append(f'<linearGradient id="g">{grad}</linearGradient>')
    out.append('<g class="fx" clip-path="url(#face)"><path class="s1" fill="url(#g)" d="M40 0h60l-50 240h-60z"/></g>')
    # name
    x0, word = 254, ME["name"]
    cols = sum(len(FONT5[c].split()[0]) + 1 for c in word) - 1
    p, y0 = min(12, (W - 2 - x0) / cols), 56
    lit, cx = set(), 0
    for ch in word:
        r5 = FONT5[ch].split()
        lit |= {(cx + i, r) for r, bits in enumerate(r5) for i, b in enumerate(bits) if b == "1"}
        cx += len(r5[0]) + 1
    clip = ""
    for c in range(cols):
        for r in range(7):
            x, y = x0 + c * p, y0 + r * p
            if (c, r) not in lit:
                out.append(sq(x, y, p * .84, t["ramp"][0]))
                continue
            clip += f"M{f(x)} {f(y)}h{f(p * .84)}v{f(p * .84)}h-{f(p * .84)}z"
            cell = sq(x, y, p * .84, t["ramp"][rnd.choices((2, 3, 4), (1, 4, 5))[0]], "pop", .9 + c * .05 + r * .035)
            out.append(f'<g class="tw" style="animation-delay:{f(wave(x))}s">{cell}</g>')
    out.append(f'<clipPath id="nm"><path d="{clip}"/></clipPath><g class="fx" clip-path="url(#nm)"><path class="s2" fill="url(#g)" d="M100 40h70l-40 110h-70z"/></g>')
    out.append(up(.5, text(x0, 36, f'@{ME["user"]} / {ME["place"]}', 13, t["soft"])))
    out.append(up(2.6, text(x0, 164, ME["full_name"], 17, t["ink"], 700)))
    out.append(up(2.8, text(x0, 189, ME["role"], 14, t["ink"])))
    out.append(up(3, text(x0, 212, ME["focus"], 13, t["accent"], 600)))
    return svg(236, f'{ME["full_name"]}, {ME["place"]}. {ME["role"]}. {ME["focus"]}.', out, css)


def work(t, data):
    note = "tap a row to open the app"
    if data["push"]:
        when, name = data["push"]
        note = f"latest push: {name}, {dt.date.fromisoformat(when[:10]):%d %b}"
    return svg(46, f"Selected work, {note}", heading(t, "SELECTED WORK", note))


def project(i):
    def draw(t, _):
        p, d = ME["projects"][i], .15 + i * .14
        css = (".ar{animation:ar 6s ease-in-out infinite}@keyframes ar{0%,16%,100%{transform:none}8%{transform:translate(3px,-3px)}}"
               ".ring{animation:ring 6s ease-out infinite;transform-box:fill-box;transform-origin:center}@keyframes ring{0%{opacity:.8;transform:scale(1)}35%,100%{opacity:0;transform:scale(1.5)}}")
        out = [f'<rect class="ring fx" style="animation-delay:{f(wave(0))}s" x="3" y="13" width="11" height="11" rx="2.2" fill="none" stroke="{t["accent"]}"/>',
               sq(3, 13, 11, t["ramp"][3 if i % 2 else 4] if t["lift"] > 20 else t["ramp"][3], "pop", d),
               up(d, text(28, 24, p["name"], 15, t["ink"], 700), text(126, 24, p["about"], 12.5, t["soft"]), text(W - 26, 24, p["tools"], 12, t["accent"], anchor="end")),
               f'<path class="ar" style="animation-delay:{f(wave(W - 14))}s" d="M{W - 14} 24l8-8m-6.500 0h6.500v6.500" fill="none" stroke="{t["soft"]}" stroke-width="1.5"/>']
        return svg(37, f'{p["name"]}: {p["about"]}. {p["tools"]}', out, css)
    return draw


def experience(t, _):
    rows, gap = ME["experience"], 50
    end = 62 + gap * (len(rows) - 1)
    css = f".run{{animation:run 6s cubic-bezier(.5,0,.5,1) 4s infinite both}}@keyframes run{{0%{{opacity:0;transform:none}}8%{{opacity:1}}70%{{opacity:1;transform:translateY({end - 62}px)}}80%,100%{{opacity:0;transform:translateY({end - 62}px)}}}}"
    out = heading(t, "EXPERIENCE") + [f'<path d="M8.500 62V{end}" stroke="{t["line"]}" stroke-width="2"/>',
                                      f'<path class="run fx" d="M8.500 50v22" stroke="{t["accent"]}" stroke-width="3" stroke-linecap="round"/>']
    for i, (what, detail, when) in enumerate(rows):
        y, d = 62 + i * gap, .2 + i * .2
        out += [sq(3, y - 6, 11, t["accent"] if i == 0 else t["ramp"][3], "pop", d),
                up(d, text(28, y + 5, what, 14, t["ink"], 700), text(W - 2, y + 5, when, 12, t["soft"], anchor="end"), text(28, y + 24, detail, 12.5, t["soft"]))]
    return svg(end + 40, "Experience. " + ". ".join(f"{a}, {c}: {b}" for a, b, c in rows), out, css)


def stack(t, _):
    icons, mode = json.load(open("data/icons.json")), "dark" if t["lift"] > 20 else "light"
    css = ".dim{animation:dim 6s ease-in-out infinite}@keyframes dim{0%,16%,100%{opacity:1}8%{opacity:.45}}"
    out = heading(t, "LANGUAGES & STACK")
    for i, ic in enumerate(icons):
        x, y = 55 + i % 6 * 110, 58 + i // 6 * 78
        back = f'<path fill="{ic["behind"]}" d="M1 1h22v22H1z"/>' if ic["behind"] else ""
        out.append(f'<g class="dim" style="animation-delay:{f(wave(x))}s"><g class="pop" style="animation-delay:{f(.15 + i * .07)}s">'
                   f'<g transform="translate({x - 15} {y}) scale(1.25)">{back}<path fill="{ic[mode]}" d="{ic["path"]}"/></g></g></g>')
        out.append(text(x, y + 50, ic["name"], 12.5, t["soft"], anchor="middle"))
    return svg(48 + (len(icons) + 5) // 6 * 78, "Stack: " + ", ".join(i["name"] for i in icons), out, css)


def longest(days):
    best = run = 0
    for _, l in days:
        run = run + 1 if l else 0
        best = max(best, run)
    return best


def activity(t, data):
    days, p, y0 = data["days"], 12.46, 134
    first, last = (dt.date.fromisoformat(days[i][0]) for i in (0, -1))
    out = heading(t, "PUBLIC ACTIVITY", f"{first:%b %Y} - {last:%b %Y}")
    weeks = [any(l for _, l in days[i:i + 7]) for i in range(0, len(days), 7)]  # GitHub's calendar starts on a Sunday
    facts = [(f'{data["total"]:,}', "contributions"), (str(sum(1 for _, l in days if l)), "active days"),
             (str(longest(days)), "day best streak"), (f"{sum(weeks)}/{len(weeks)}", "active weeks")]
    for i, (n, lab) in enumerate(facts):
        x = 2 + i * 168
        out.append(up(.2 + i * .15, text(x, 76, n, 28, t["ink"], 700), text(x, 96, lab, 12.5, t["soft"])))
    css = ".w{animation:w 6s ease-in-out infinite}@keyframes w{0%,16%,100%{opacity:1}8%{opacity:.3}}"
    off, cols, seen = (first.weekday() + 1) % 7, {}, None
    for i, (d, l) in enumerate(days):
        c, r = divmod(i + off, 7)
        out.append(sq(1 + c * p, y0 + r * p, 10.4, t["ramp"][0]))
        if l:
            cols.setdefault(c, []).append(sq(1 + c * p, y0 + r * p, 10.4, t["ramp"][l], "pop", .3 + c * .035 + r * .05))
        if r == 0 and d[5:7] != seen:
            if (seen or int(d[8:]) < 15) and c * p + 26 < W:
                out.append(text(1 + c * p, y0 - 8, dt.date.fromisoformat(d).strftime("%b"), 11.5, t["soft"]))
            seen = d[5:7]
    for c, cells in cols.items():
        out.append(f'<g class="w" style="animation-delay:{f(wave(c * p))}s">{"".join(cells)}</g>')
    return svg(228, "GitHub activity in the last year: " + ", ".join(f"{a} {b}" for a, b in facts), out, css)


def languages(t, data):
    langs = sorted(data["languages"].items(), key=lambda kv: -kv[1])
    total = sum(n for _, n in langs)
    s = min(34, (W - 4) / total)
    css = ".w{animation:w 6s ease-in-out infinite}@keyframes w{0%,16%,100%{opacity:1}8%{opacity:.45}}"
    out, k, lx = heading(t, "REPOS BY LANGUAGE", "one square, one repo"), 0, 2
    shades = [t["ramp"][4], t["ramp"][3], t["ramp"][2], t["ramp"][1]]
    for i, (lang, n) in enumerate(langs):
        fill = shades[min(i, 3)]
        for _ in range(n):
            out.append(f'<g class="w" style="animation-delay:{f(wave(k * s))}s">{sq(2 + k * s, 52, s - 5, fill, "pop", .2 + k * .06)}</g>')
            k += 1
        lab = f"{lang} {n}"
        if lx + 17 + len(lab) * 7.6 < W:
            out.append(sq(lx, 98, 10, fill) + text(lx + 16, 107, lab, 12.5, t["soft"]))
            lx += 16 + len(lab) * 7.6 + 20
    return svg(124, "Public repos by main language: " + ", ".join(f"{a} {b}" for a, b in langs), out, css)


def link(i):
    def draw(t, _):
        w, lab = 212, list(ME["links"])[i]
        css = f".glow{{animation:glow 6s ease-in-out infinite}}@keyframes glow{{0%,16%,100%{{stroke:{t['line']}}}8%{{stroke:{t['accent']}}}}}"
        return svg(44, lab, [f'<rect class="glow" style="animation-delay:{f(wave(i * W / 3))}s" x="1" y="1" width="{w - 2}" height="42" rx="8" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>',
                             text(w / 2, 27, lab, 14.5, t["ink"], 700, "middle")], css, w)
    return draw


def fetch():
    q = """query($u:String!){user(login:$u){
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionLevel}}}}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{homepageUrl pushedAt primaryLanguage{name}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": ME["user"]}}).encode(),
                                 {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    return parse(json.load(urllib.request.urlopen(req, timeout=30)))


def parse(res):
    if res.get("errors") or not (res.get("data") or {}).get("user"):
        sys.exit(f"GitHub returned no data, cards left as they were: {res.get('errors')}")
    u = res["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    lv = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    langs = {}
    for r in u["repositories"]["nodes"]:
        if r["primaryLanguage"]:
            langs[r["primaryLanguage"]["name"]] = langs.get(r["primaryLanguage"]["name"], 0) + 1
    live = {p["live"]: p["name"] for p in ME["projects"]}  # by site, since a project can move to a new repo
    push = max(((r["pushedAt"], live[r["homepageUrl"]]) for r in u["repositories"]["nodes"] if r["homepageUrl"] in live), default=None)
    return {"push": push, "total": cal["totalContributions"], "languages": langs,
            "days": [[d["date"], lv.index(d["contributionLevel"])] for w in cal["weeks"] for d in w["contributionDays"]]}


def pic(n, alt, w="100%"):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="cards/{n}-dark.svg">'
            f'<img src="cards/{n}-light.svg" width="{w}" alt="{escape(alt, {chr(34): "&quot;"})}"></picture>')


def readme(data):
    ps = ME["projects"]
    rows = "\n".join(f'<a href="{p["live"]}">{pic(p["name"].lower(), p["name"] + ": " + p["about"])}</a>' for p in ps)
    links = "\n".join(f'<a href="{escape(u)}">{pic(k.lower(), k, "32%")}</a>' for k, u in ME["links"].items())
    jobs = "Experience: " + "; ".join(f"{a} ({c})" for a, _, c in ME["experience"])
    names = "Stack: " + ", ".join(i["name"] for i in json.load(open("data/icons.json")))
    return f"""<!-- Built by build.py. Edit profile.json instead of this file. -->

<p>{pic("hero", f"{ME['full_name']}. {ME['role']}. {ME['focus']}.")}</p>

<p align="center">
{links}
</p>

<p>{pic("experience", jobs)}</p>

<p>
{pic("work", "Selected work")}
{rows}
</p>

<p>{pic("stack", names)}</p>

<p>{pic("activity", f"{data['total']:,} GitHub contributions in the last year")}</p>

<p>{pic("languages", "Public repos by main language")}</p>
"""


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fresh = fetch()
        json.dump(fresh, open("data/snapshot.json", "w"))
    data = json.load(open("data/snapshot.json"))
    cards = {"hero": hero, "work": work, "experience": experience, "stack": stack, "activity": activity, "languages": languages}
    cards |= {p["name"].lower(): project(i) for i, p in enumerate(ME["projects"])} | {k.lower(): link(i) for i, k in enumerate(ME["links"])}
    os.makedirs("cards", exist_ok=True)
    for name, draw in cards.items():
        for mode, t in THEMES.items():
            with open(f"cards/{name}-{mode}.svg", "w", encoding="utf-8") as fh:
                fh.write(draw(t, data))
    open("README.md", "w", encoding="utf-8").write(readme(data))
    print(f"built README.md and {len(cards) * 2} cards")
