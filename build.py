"""Builds the profile banner from my contribution history.

GitHub strips <style> from READMEs but will show an SVG, and an SVG can hold
HTML and CSS in a <foreignObject>. Images can't load web fonts, so each file
carries only the glyphs it uses.

    pip install fonttools brotli
    python build.py            # uses data/contributions.json
    GITHUB_TOKEN=... python build.py   # refreshes it first
"""
import base64, datetime, html, io, json, math, os, pathlib, re, urllib.request
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).parent
CSS = (ROOT / "src/style.css").read_text()
DATA = ROOT / "data/contributions.json"
USER = "Joyhacks"

# Steel, from cold to hot. Positions are a share of the tallest bar.
HEAT = {
    "dark": [(0, "#3b2422"), (.12, "#7a2a16"), (.34, "#d9430f"), (.6, "#ff6a24"), (.85, "#ffae4a"), (1, "#ffe9ae")],
    "light": [(0, "#e9b9a4"), (.12, "#ee9468"), (.34, "#f4692f"), (.6, "#e64a12"), (.85, "#b93408"), (1, "#7c1f05")],
}
PLATE = {"dark": "#232b34", "light": "#e0e5ea"}

MARK = '<svg class="mark" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg"><rect width="64" height="64" rx="3" fill="#212932"/><path d="M14 50 26 14h8l12 36h-8l-3-9H23l-3 9Zm11-16h8l-4-12Z" fill="#FF5B1F"/><path d="M42 14h12v7h-5v7h5v7h-5v15h-7Z" fill="#EEF1F3"/></svg>'


def refresh(token):
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": USER},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    DATA.write_text(json.dumps({"total": cal["totalContributions"], "start": days[0]["date"], "days": [d["contributionCount"] for d in days]}))


def font_css(body):
    font = TTFont(ROOT / "src/fonts/dm-sans.woff2", recalcTimestamp=False)
    s = subset.Subsetter(subset.Options(layout_features=["kern", "tnum"]))
    s.populate(text=html.unescape(re.sub(r"<[^>]+>", " ", body)))
    s.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return f'@font-face{{font-family:"DM Sans";font-weight:100 1000;src:url(data:font/woff2;base64,{data}) format("woff2")}}'


def mix(stops, t):
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            k = (t - a) / (b - a)
            rgb = [round(int(ca[i:i + 2], 16) * (1 - k) + int(cb[i:i + 2], 16) * k) for i in (1, 3, 5)]
            return "#%02x%02x%02x" % tuple(rgb)
    return stops[-1][1]


def skyline(data, theme, left, right, base, tall, depth):
    """One bar per day. Weeks run left to right, Sunday at the back."""
    days, peak = data["days"], max(max(data["days"]), 1)
    start = datetime.date.fromisoformat(data["start"])
    weeks = math.ceil(len(days) / 7)
    dx, dy = depth
    step = (right - left - 7 * dx) / weeks
    w = step * .8
    sx, sy = dx * .78, dy * .78
    heat = HEAT[theme]
    defs, plates, bars = "", "", ""
    for d in range(7):
        y = base - (6 - d) * dy
        stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in heat)
        defs += f'<linearGradient id="g{d}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{y:.1f}" y2="{y - tall:.1f}">{stops}</linearGradient>'
    for wk in range(weeks):
        col = ""
        for d in range(7):
            i = wk * 7 + d
            if i >= len(days):
                break
            x, y = left + wk * step + (6 - d) * dx, base - (6 - d) * dy
            plates += f"M{x:.1f} {y:.1f}h{w:.1f}l{sx:.1f} {-sy:.1f}h{-w:.1f}z"
            if not days[i]:
                continue
            t = math.sqrt(days[i] / peak)
            h = max(tall * t, 3)
            col += (
                f'<path fill="url(#g{d})" d="M{x:.1f} {y:.1f}v{-h:.1f}h{w:.1f}v{h:.1f}z"/>'
                f'<path fill="url(#g{d})" d="M{x + w:.1f} {y:.1f}v{-h:.1f}l{sx:.1f} {-sy:.1f}v{h:.1f}z"/>'
                f'<path fill="#000" opacity=".28" d="M{x + w:.1f} {y:.1f}v{-h:.1f}l{sx:.1f} {-sy:.1f}v{h:.1f}z"/>'
                f'<path fill="{mix(heat, min(1, t + .1))}" d="M{x:.1f} {y - h:.1f}h{w:.1f}l{sx:.1f} {-sy:.1f}h{-w:.1f}z"/>'
            )
        if col:
            bars += f'<g class="bar" style="animation-delay:{.15 + wk * .018:.2f}s">{col}</g>'
    labels, last = "", -9
    for wk in range(weeks - 2):
        day = start + datetime.timedelta(days=wk * 7)
        if wk and day.day <= 7 and wk - last >= (4 if tall > 120 else 8):
            labels += f'<text x="{left + wk * step:.1f}" y="{base + 22}">{day:%b}</text>'
            last = wk
    css = f"""text{{font:500 13px "DM Sans",system-ui,sans-serif;fill:{'#a9b4bf' if theme == 'dark' else '#4f5b67'}}}
@media (prefers-reduced-motion:no-preference){{.bar{{transform-origin:0 {base}px;animation:rise .7s cubic-bezier(.2,.8,.2,1) both}}}}
@keyframes rise{{from{{transform:scaleY(0)}}}}"""
    return f'<style>{css}</style><defs>{defs}</defs><path fill="{PLATE[theme]}" d="{plates}"/>{bars}{labels}'


def write(name, w, h, cls, body, label, art=None, inset=0, gutter=0):
    for theme, ground, edge in (("dark", "#14191f", "#2c3640"), ("light", "#f3f5f7", "#d5dbe1")):
        drawn = art(theme) if art else ""
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">'
            f"<style>{font_css(body + drawn)}{CSS}</style>"
            f'<rect x="{inset + .5}" y=".5" width="{w - 1 - gutter}" height="{h - 1}" rx="12" fill="{ground}" stroke="{edge}"/><g transform="translate({inset})">{drawn}</g>'
            f'<foreignObject width="{w}" height="{h}"><div xmlns="http://www.w3.org/1999/xhtml" class="root {theme} {cls}">{body}</div></foreignObject></svg>\n'
        )
        (ROOT / "assets" / f"{name}-{theme}.svg").write_text(svg)


def icon(name, x, y, size, theme):
    """Inlined as a data URI, so gradient ids in one logo can't clash with another."""
    svg = (ROOT / f"src/icons/{name}.svg").read_text()
    if name == "nextjs" and theme == "dark":
        svg = svg.replace('r="64"/>', 'r="61" stroke="#eef1f3" stroke-width="5"/>', 1)
    if name in ("vercel", "mail"):
        svg = svg.replace("<svg ", f'<svg fill="{"#eef1f3" if theme == "dark" else "#14191f"}" ', 1)
    if name == "make":
        svg = svg.replace("<svg ", f'<svg fill="{"#b06bff" if theme == "dark" else "#6d00cc"}" ', 1)
    if name == "django" and theme == "dark":
        svg = re.sub("#092e20", "#44b78b", svg, flags=re.I)
    data = base64.b64encode(svg.encode()).decode()
    return f'<image x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" href="data:image/svg+xml;base64,{data}"/>'


STACK = [
    ("typescript", "TypeScript"), ("react", "React"), ("nextjs", "Next.js"), ("nodejs", "Node.js"),
    ("supabase", "Supabase"), ("postgresql", "PostgreSQL"), ("python", "Python"), ("django", "Django"),
    ("n8n", "n8n"), ("make", "Make"), ("capacitor", "Capacitor"), ("vercel", "Vercel"),
]


def stack(theme, pad, step, cols, size, top, row):
    ink = "#a9b4bf" if theme == "dark" else "#4f5b67"
    out = f'<style>text{{font:500 14px "DM Sans",system-ui,sans-serif;fill:{ink}}}</style>'
    for i, (name, label) in enumerate(STACK):
        x, y = pad + step * (i % cols), top + row * (i // cols)
        out += icon(name, x, y, size, theme)
        out += f'<text x="{x:.1f}" y="{y + size + 24}">{label}</text>'
    return out


def button(theme, w, h, name, label, pad, size, font):
    ink = "#eef1f3" if theme == "dark" else "#14191f"
    mark = MARK.replace('class="mark"', f'x="{pad}" y="{(h - size) / 2}" width="{size}" height="{size}"') if name == "site" else icon(name, pad, (h - size) / 2, size, theme)
    return f'<style>text{{font:600 {font}px "DM Sans",system-ui,sans-serif;fill:{ink}}}</style>{mark}<text x="{pad + size + 10}" y="{h / 2 + font * .35:.1f}">{label}</text>'


def picture(name, alt, width="100%"):
    return (
        "<picture>"
        f'<source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/{name}-mobile-dark.svg">'
        f'<source media="(max-width: 600px)" srcset="assets/{name}-mobile-light.svg">'
        f'<source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
        f'<img src="assets/{name}-light.svg" width="{width}" alt="{html.escape(alt)}"></picture>'
    )


def main():
    if token := os.environ.get("GITHUB_TOKEN"):
        refresh(token)
    data = json.loads(DATA.read_text())
    (ROOT / "assets").mkdir(exist_ok=True)

    hero = f"""{MARK}<h1>Built hot.<br/>Made to last.</h1>
<h2>Adeola Ilori, senior full-stack engineer</h2>
<p>I build SaaS products, mobile apps and automations, and take over the ones that broke.</p>"""
    alt = f"Built hot. Made to last. Adeola Ilori, senior full-stack engineer. {data['total']:,} GitHub contributions in the last year, drawn as a skyline."

    def total(x, y):
        return f'<text x="{x}" y="{y}" text-anchor="end">{data["total"]:,} contributions in the last year</text>'

    write("hero", 840, 584, "hero", hero, alt, lambda t: skyline(data, t, 40, 800, 512, 136, (6, 7)) + total(800, 559))
    write("hero-mobile", 400, 462, "hero m", hero, alt, lambda t: skyline(data, t, 24, 376, 394, 88, (3, 4)) + total(376, 443))

    work = """<div><b>iOS</b><h3>SlabMath</h3><p>Lovable web app taken through Apple review</p></div>
<div><b>33 cities</b><h3>Cook In Rio</h3><p>Bookings synced to calendars and CRM</p></div>
<div><b>200+</b><h3>YUFixit</h3><p>Local pages, each checked before it ships</p></div>"""
    work_alt = "Client work: SlabMath on the App Store, Cook In Rio booking automation across 33 cities, YUFixit with 200+ local pages."
    write("work", 840, 186, "work", work, work_alt)
    write("work-mobile", 400, 302, "work m", work.replace("33 cities", "33").replace("Bookings synced", "Bookings in 33 cities synced"), work_alt)

    stack_alt = "I work in " + ", ".join(label for _, label in STACK) + "."
    write("stack", 840, 224, "", "", stack_alt, lambda t: stack(t, 40, 132, 6, 40, 30, 94))
    write("stack-mobile", 400, 300, "", "", stack_alt, lambda t: stack(t, 24, 94, 4, 38, 26, 90))

    # Three images at a third of the width each. The gutters are inside the
    # images so the row lines up with the panels above at any size.
    links = [
        ("site", "adeolaforgehq.com", "Website", "https://adeolaforgehq.com"),
        ("linkedin", "LinkedIn", "LinkedIn", "https://www.linkedin.com/in/ilori-adeola-joy-7b551a352"),
        ("mail", "Email me", "Email", "mailto:adeola@adeolaforgehq.com"),
    ]
    row = ""
    for i, (name, label, short, href) in enumerate(links):
        write(f"link-{name}", 280, 64, "", "", label, lambda t: button(t, 280, 64, name, label, 24, 26, 18), (0, 4, 8)[i], 8)
        write(f"link-{name}-mobile", 133, 50, "", "", label, lambda t: button(t, 133, 50, name, short, 13, 20, 15), (0, 2, 4)[i], 4)
        row += f'<a href="{href}">{picture("link-" + name, label, "33.33%")}</a>'

    page = (ROOT / "src/README.template.md").read_text()
    page = page.replace("{{hero}}", picture("hero", alt)).replace("{{work}}", picture("work", work_alt))
    page = page.replace("{{stack}}", picture("stack", stack_alt)).replace("{{links}}", row)
    (ROOT / "README.md").write_text(page)


if __name__ == "__main__":
    main()
