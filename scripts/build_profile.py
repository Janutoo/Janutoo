#!/usr/bin/env python3
"""Build the animated profile from projects.json.

Writes:
  assets/hero.svg            aurora header: terminal (whoami + systemctl) and a radar scanning the stack
  assets/stack.svg           the whole stack grouped by area
  assets/ship.svg            container ship: tracked crossing, crane unload, car drives out
  assets/footer.svg          terminal "exit" footer
  assets/telegram.svg        phone demo of car-auction-radar posting an offer
  assets/cards/<slug>.svg    one animated card per live project
and the projects section of README.md (between the PROJECTS markers).

To add a project: edit projects.json, run `python3 scripts/build_profile.py`, commit.
"""
from __future__ import annotations

import json
import math
import re
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "projects.json").read_text(encoding="utf-8"))
ASSETS = ROOT / "assets"
RAW = "assets"  # README uses paths relative to the repo

FONT = "'Inter','Segoe UI',Helvetica,Arial,sans-serif"
MONO = "'Fira Code','JetBrains Mono',Consolas,monospace"
STACK_COLORS = {
    "Python": "#3776AB", "Playwright": "#2EAD33", "Telegram": "#26A5E4", "SQLite": "#0F80CC",
    "Typer": "#8b949e", "pytest": "#0A9EDC", "GitHub Actions": "#2088FF", "Flask": "#8b949e",
    "Docker": "#2496ED", "JavaScript": "#F7DF1E", "GSAP": "#88CE02", "HTML5": "#E34F26",
    "TypeScript": "#3178C6", "React Native": "#61DAFB", "Expo": "#8b949e", "Selenium": "#43B02A",
    "Google Maps": "#4285F4", "FastAPI": "#009688", "PostgreSQL": "#4169E1", "Node.js": "#5FA04E",
    "Java": "#ED8B00", "C++": "#00599C", "CSS": "#663399", "Linux": "#FCC624", "systemd": "#8b949e", "Git": "#F05032",
    "Telegram Bot API": "#26A5E4", "REST APIs": "#22d3ee", "CI/CD": "#34d399", "VPS": "#a855f7", "Web scraping": "#f472b6",
    "AWS": "#FF9900", "Headless CMS": "#8b5cf6", "asyncio": "#3776AB",
}
PALETTE = ["#22d3ee", "#34d399", "#3b82f6", "#f59e0b", "#f472b6"]


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def theme_css(extra: str = "") -> str:
    return f"""<style>
    .bg {{ fill: #0a0d14; }} .ink {{ fill: #f0f6fc; }} .mut {{ fill: #8b949e; }} .line {{ stroke: #1f2937; }}
    text {{ font-family: {FONT}; }} .mono {{ font-family: {MONO}; }}
    @media (prefers-color-scheme: light) {{
      .bg {{ fill: #ffffff; }} .ink {{ fill: #0f172a; }} .mut {{ fill: #475569; }} .line {{ stroke: #e2e8f0; }}
    }}
    {extra}
  </style>"""


# ---------------------------------------------------------------- stack (bento cards)
STACK_GROUPS = [
    ("⌨️", "Languages", ["Python", "TypeScript", "JavaScript", "Java", "C", "C++"]),
    ("🎨", "Frontend", ["React", "Next.js", "React Native", "HTML5", "CSS"]),
    ("🗄️", "Backend & data", ["Node.js", "FastAPI", "Flask", "PostgreSQL", "SQLAlchemy", "REST APIs", "Headless CMS"]),
    ("🧪", "Testing", ["pytest", "Jest", "Vitest", "Playwright"]),
    ("🐳", "DevOps & cloud", ["Docker", "GitHub Actions", "CI/CD", "AWS", "Terraform", "Linux", "Git"]),
]
MONOGRAM = {"Telegram Bot API": "TG", "Web scraping": "WS", "REST APIs": "{}", "Headless CMS": "CMS", "asyncio": "aio",
            "CI/CD": "CI", "AWS": "AWS"}
LIGHT_BG = {"JavaScript", "Linux", "React Native", "GSAP", "AWS"}  # brand colours that need dark text
ICON_FILES = {"Python": "python", "TypeScript": "typescript", "JavaScript": "javascript", "Java": "java", "C++": "cplusplus",
              "C": "c", "HTML5": "html5", "CSS": "css3", "Flask": "flask", "SQLite": "sqlite", "React": "react",
              "React Native": "react", "Next.js": "nextjs", "Node.js": "nodejs", "FastAPI": "fastapi",
              "PostgreSQL": "postgresql", "SQLAlchemy": "sqlalchemy", "Jest": "jest", "Vitest": "vitest",
              "Terraform": "terraform", "Expo": "expo", "Playwright": "playwright", "pytest": "pytest", "Docker": "docker",
              "GitHub Actions": "githubactions", "Linux": "linux", "Git": "git"}  # logos from devicon (MIT), see assets/icons/LICENSE-devicon.txt


def icon_uri(name: str) -> str | None:
    import base64
    f = ICON_FILES.get(name)
    path = ASSETS / "icons" / f"{f}.svg" if f else None
    if not path or not path.exists():
        return None
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()


def stack_svg() -> str:
    """The stack as an airport departures board: split-flap group names, logos with names, ONLINE status per row."""
    W, row_h, top = 900, 32, 70
    H = top + len(STACK_GROUPS) * row_h + 18
    short = {"Telegram Bot API": "Telegram", "Web scraping": "Scraping", "GitHub Actions": "GH Actions", "PostgreSQL": "Postgres",
             "REST APIs": "REST API"}
    flap_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    total = sum(len(i) for _, _, i in STACK_GROUPS)
    out = []
    for gi, (emo, title, items) in enumerate(STACK_GROUPS):
        y = top + gi * row_h
        b = 0.5 + gi * 0.35
        out.append(f'<rect x="16" y="{y}" width="{W - 32}" height="{row_h - 5}" rx="5" class="row"/>')
        word = title.split(" ")[0].upper()
        for k, ch in enumerate(word):
            cx, t0 = 26 + k * 15, b + k * 0.06
            seq = [flap_chars[(gi * 7 + k * 3 + j * 5) % 26] for j in range(3)] + [ch]
            letters = "".join(
                f'<text x="{cx + 6.5}" y="{y + 18.5}" text-anchor="middle" class="mono flapt" visibility="hidden">{escape(c)}'
                f'<set attributeName="visibility" to="visible" begin="{t0 + j * 0.09:.2f}s"'
                + (' fill="freeze"' if j == len(seq) - 1 else f' end="{t0 + (j + 1) * 0.09:.2f}s"') + '/></text>'
                for j, c in enumerate(seq))
            out.append(f'<rect x="{cx}" y="{y + 4}" width="13" height="19" rx="2" class="flap"/>'
                       f'<line x1="{cx}" y1="{y + 13.5}" x2="{cx + 13}" y2="{y + 13.5}" class="hinge"/>{letters}')
        x, g = 178.0, []
        for name in items:
            lab = short.get(name, name)
            uri = icon_uri(name)
            mono = MONOGRAM.get(name, name[:2])
            ic = (f'<rect x="{x}" y="{y + 3.5}" width="20" height="20" rx="5" class="tile"/>'
                  f'<image x="{x + 2.5}" y="{y + 6}" width="15" height="15" href="{uri}"/>' if uri else
                  f'<rect x="{x}" y="{y + 3.5}" width="20" height="20" rx="5" fill="{STACK_COLORS.get(name, "#22d3ee")}"/>'
                  f'<text x="{x + 10}" y="{y + 17}" text-anchor="middle" font-size="{8.5 if len(mono) < 3 else 6.8}" font-weight="800" '
                  f'fill="{"#0f172a" if name in LIGHT_BG else "#ffffff"}" class="mono">{escape(mono)}</text>')
            g.append(f'<g><title>{escape(name)}</title>{ic}<text x="{x + 25}" y="{y + 18}" font-size="11.5" class="ink">{escape(lab)}</text></g>')
            x += 25 + max(len(lab), 4) * 6.6 + 10
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{b + 0.45:.2f}s" dur="0.3s" fill="freeze"/>{"".join(g)}</g>')
        out.append(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{b + 0.75:.2f}s" fill="freeze"/>'
                   f'<circle cx="{W - 92}" cy="{y + 13.5}" r="3.5" class="okc"><animate attributeName="opacity" values="1;.3;1" dur="2s" '
                   f'begin="{gi * 0.3:.1f}s" repeatCount="indefinite"/></circle>'
                   f'<text x="{W - 82}" y="{y + 18}" font-size="11.5" font-weight="700" letter-spacing="1" class="mono ok">ONLINE</text></g>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="My stack ({total} technologies): {escape('; '.join(t + ': ' + ', '.join(i) for _, t, i in STACK_GROUPS))}">
  {theme_css('''.term { fill: #0b1020; stroke: #263043; } .bar { fill: #111827; } .ttl { fill: #8b949e; font-size: 12px; } .ok { fill: #34d399; } .okc { fill: #34d399; }
    .row { fill: #111827; stroke: #1f2937; } .flap { fill: #1e293b; } .hinge { stroke: #0b1020; stroke-width: 1; opacity: .6; } .flapt { fill: #fbbf24; font-size: 12.5px; font-weight: 700; }
    .tile { fill: #f1f5f9; } .hdr { fill: #8b949e; font-size: 10.5px; letter-spacing: 1.6px; }
    @media (prefers-color-scheme: light) { .term { fill: #ffffff; stroke: #cbd5e1; } .bar { fill: #f1f5f9; } .ttl { fill: #475569; } .ok { fill: #059669; }
      .okc { fill: #059669; } .row { fill: #f8fafc; stroke: #e2e8f0; } .flap { fill: #0f172a; } .hinge { stroke: #334155; } .tile { fill: #ffffff; stroke: #e2e8f0; }
      .hdr { fill: #475569; } }''')}
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" class="term"/>
  <path d="M1 13a12 12 0 0 1 12-12h{W - 26}a12 12 0 0 1 12 12v18H1z" class="bar"/>
  <circle cx="20" cy="16" r="5" fill="#ff5f57"/><circle cx="37" cy="16" r="5" fill="#febc2e"/><circle cx="54" cy="16" r="5" fill="#28c840"/>
  <text x="{W / 2}" y="20" text-anchor="middle" class="mono ttl">mission-control — stack departures · {total} technologies</text>
  <text x="26" y="58" class="mono hdr">MODULE</text><text x="178" y="58" class="mono hdr">TECHNOLOGIES</text><text x="{W - 92}" y="58" class="mono hdr">STATUS</text>
  {''.join(out)}
</svg>
"""


# ---------------------------------------------------------------- hero
def _typed(line_id: str, x: float, y: float, width: float, begin: float, dur: float, body: str) -> str:
    """A line revealed left to right like typing."""
    return (f'<clipPath id="{line_id}"><rect x="{x - 2}" y="{y - 40}" width="0" height="56">'
            f'<animate attributeName="width" from="0" to="{width}" begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>'
            f'<g clip-path="url(#{line_id})">{body}</g>')


def hero_svg() -> str:
    words = ["Telegram bots", "automation", "developer tools", "DevOps & CI/CD", "web apps"]
    cw = 8.6  # approx. monospace char width at 14px
    X = 46
    lines, t = [], 0.4

    def cmd(i, y, text, extra_after=0.25):
        nonlocal t
        body = (f'<text x="{X}" y="{y}" class="mono t14"><tspan class="ok">$</tspan> '
                f'<tspan class="ink">{escape(text)}</tspan></text>')
        d = 0.045 * len(text) + 0.2
        lines.append(_typed(f"l{i}", X, y, (len(text) + 3) * 9.6, t, d, body))
        t += d + extra_after

    def out(i, y, body, n_chars, d=0.25):
        nonlocal t
        lines.append(_typed(f"l{i}", X, y, n_chars * cw + 40, t, d, body))
        t += d + 0.12

    cmd(0, 86, "whoami")
    # name with a short RGB-split glitch every few seconds
    gk = "0;0.86;0.87;0.89;0.91;0.93;0.95;1"
    name_attrs = f'x="{X - 2}" y="138" font-size="46" font-weight="800" letter-spacing="-1"'
    glitch = (
        f'<text {name_attrs} fill="#f472b6" opacity="0">Kamil Janusz'
        f'<animate attributeName="opacity" values="0;0;0.85;0;0.85;0.6;0;0" keyTimes="{gk}" dur="4.5s" repeatCount="indefinite"/>'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;-4 1;3 -1;-3 0;2 1;0 0;0 0" keyTimes="{gk}" dur="4.5s" repeatCount="indefinite"/></text>'
        f'<text {name_attrs} fill="#22d3ee" opacity="0">Kamil Janusz'
        f'<animate attributeName="opacity" values="0;0;0.85;0;0.85;0.6;0;0" keyTimes="{gk}" dur="4.5s" repeatCount="indefinite"/>'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;4 -1;-3 1;3 0;-2 -1;0 0;0 0" keyTimes="{gk}" dur="4.5s" repeatCount="indefinite"/></text>'
        f'<text {name_attrs} fill="url(#nameBase)">Kamil Janusz'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;2 0;-2 0;1 0;0 0;0 0;0 0" keyTimes="{gk}" dur="4.5s" repeatCount="indefinite"/></text>'
        # a horizontal slice that jumps sideways
        f'<clipPath id="slice"><rect x="0" y="112" width="600" height="9">'
        f'<animate attributeName="y" values="112;112;104;124;114;112;112;112" keyTimes="{gk}" dur="4.5s" repeatCount="indefinite"/></rect></clipPath>'
        f'<g clip-path="url(#slice)" opacity="0"><animate attributeName="opacity" values="0;0;1;1;1;1;0;0" keyTimes="{gk}" dur="4.5s" repeatCount="indefinite"/>'
        f'<text {name_attrs} fill="#e6edf3" transform="translate(10,0)">Kamil Janusz</text></g>')
    out(1, 138, glitch, 50, 0.5)
    cmd(2, 178, "systemctl status kamil.service")
    out(3, 204, f'<text x="{X}" y="204" class="mono t13"><tspan class="ok">●</tspan> <tspan class="ink">kamil.service</tspan>'
                f'<tspan class="mut"> - Fullstack Developer</tspan></text>', 40)
    out(4, 226, f'<text x="{X}" y="226" class="mono t13 mut">Active: <tspan class="ok">active (running)</tspan> · building 24/7</text>', 48)
    builds_at, builds_y = t, 248
    out(5, 248, f'<text x="{X}" y="248" class="mono t13 mut">Builds:</text>', 12)
    out(6, 282, f'<text x="{X}" y="282" class="mono t13"><tspan class="mut">[</tspan><tspan class="ok">  OK  </tspan>'
                f'<tspan class="mut">]</tspan> <tspan class="ink">Started car-auction-radar.service</tspan></text>', 44)
    cursor_at = t
    n, step = len(words), 2.2
    dur = n * step
    rot = []
    for i, w in enumerate(words):
        a, b = i / n, (i + 1) / n
        f = 0.15 / dur
        rot.append(
            f'<text x="{X + 8 * cw}" y="{builds_y}" class="mono t13 accent2" opacity="0">{escape(w)}'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{max(a - 0.0001, 0):.4f};{a + f:.4f};{b - f:.4f};{b:.4f};1" '
            f'begin="{builds_at + 0.3:.2f}s" dur="{dur}s" repeatCount="indefinite"/></text>')

    # radar
    cx, cy, r = 735, 180, 130

    blips = [("Playwright", 150, 100), ("Python", 60, 105), ("CI/CD", 190, 60),
             ("Docker", 300, 70), ("Telegram", 230, 100), ("Linux", 350, 115)]
    sweep = 4.0
    blip_svg = []
    for name, ang, dist in blips:
        bx = cx + dist * math.cos(math.radians(ang))
        by = cy + dist * math.sin(math.radians(ang))
        beg = ang / 360 * sweep
        anchor, dx = ("end", -9) if bx > cx else ("start", 9)
        blip_svg.append(
            f'<g opacity="0.15"><animate attributeName="opacity" values="1;0.15;0.15" keyTimes="0;0.7;1" begin="{beg:.2f}s" dur="{sweep}s" repeatCount="indefinite"/>'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4" class="blip"/>'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4" fill="none" class="blipring" stroke-width="1.5">'
            f'<animate attributeName="r" values="4;16" begin="{beg:.2f}s" dur="1.2s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.9;0" begin="{beg:.2f}s" dur="1.2s" repeatCount="indefinite"/></circle>'
            f'<text x="{bx + dx:.1f}" y="{by - 8:.1f}" text-anchor="{anchor}" class="mono blabel">{escape(name)}</text></g>')
    ex = cx + r * math.cos(math.radians(-50))
    ey = cy + r * math.sin(math.radians(-50))
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="none" class="ring"/>' for rr in (44, 88, r))
    ticks = "".join(
        f'<line x1="{cx + (r - 6) * math.cos(math.radians(a)):.1f}" y1="{cy + (r - 6) * math.sin(math.radians(a)):.1f}" '
        f'x2="{cx + r * math.cos(math.radians(a)):.1f}" y2="{cy + r * math.sin(math.radians(a)):.1f}" class="ring"/>'
        for a in range(0, 360, 15))

    blobs = [
        ("#22d3ee", 180, 120, 170, "180;260;140;180", "120;90;150;120", 14),
        ("#34d399", 720, 110, 160, "720;640;780;720", "110;170;90;110", 17),
        ("#3b82f6", 460, 260, 190, "460;380;540;460", "260;220;280;260", 20),
    ]
    blob_svg = "".join(
        f'<circle cx="{x}" cy="{y}" r="{rr}" fill="{c}" opacity="0.5" filter="url(#blur)">'
        f'<animate attributeName="cx" values="{vx}" dur="{d}s" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{vy}" dur="{d}s" repeatCount="indefinite"/></circle>'
        for c, x, y, rr, vx, vy, d in blobs)
    stars = "".join(
        f'<circle cx="{(i * 97) % 880 + 10}" cy="{(i * 53) % 340 + 10}" r="{1 + i % 2}" class="star">'
        f'<animate attributeName="opacity" values="0.1;0.9;0.1" dur="{3 + i % 4}s" begin="{(i % 7) * 0.4:.1f}s" repeatCount="indefinite"/></circle>'
        for i in range(30))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="360" viewBox="0 0 900 360" role="img" aria-label="Terminal: whoami Kamil Janusz, Fullstack Developer building {escape(', '.join(words))}. A radar scans his stack.">
  {theme_css('''.star { fill: #ffffff; } .t14 { font-size: 15px; } .t13 { font-size: 13.5px; }
    .ok { fill: #34d399; } .key { fill: #22d3ee; font-weight: 700; } .accent2 { fill: #22d3ee; font-weight: 600; } .term { fill: #0b1020; fill-opacity: .82; stroke: #263043; }
    .bar { fill: #111827; } .ttl { fill: #8b949e; font-size: 12px; } .ring { stroke: #22d3ee; stroke-opacity: .28; }
    .scope { fill: #04121a; fill-opacity: .7; stroke: #22d3ee; stroke-opacity: .45; } .blip { fill: #34d399; } .blipring { stroke: #34d399; }
    .blabel { fill: #a7f3d0; font-size: 10.5px; } .cursor { fill: #e6edf3; } .chip { fill: #0b1020; fill-opacity: .85; stroke: #263043; }
    @media (prefers-color-scheme: light) { .star { fill: #94a3b8; } .ok { fill: #059669; } .key { fill: #0891b2; } .accent2 { fill: #0891b2; }
      .term { fill: #ffffff; fill-opacity: .88; stroke: #cbd5e1; } .bar { fill: #f1f5f9; } .ttl { fill: #475569; }
      .ring { stroke: #0891b2; } .scope { fill: #f0fdfa; stroke: #0891b2; } .blip { fill: #059669; } .blipring { stroke: #059669; }
      .blabel { fill: #047857; } .cursor { fill: #0f172a; } .chip { fill: #ffffff; stroke: #cbd5e1; } }''')}
  <defs>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>
    <linearGradient id="nameBase" x1="0" y1="0" x2="1" y2="0" spreadMethod="reflect">
      <stop offset="0%" stop-color="#22d3ee"/><stop offset="50%" stop-color="#34d399"/><stop offset="100%" stop-color="#3b82f6"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;1 0" dur="6s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="sweep" gradientUnits="userSpaceOnUse" x1="{cx + r}" y1="{cy}" x2="{ex:.1f}" y2="{ey:.1f}">
      <stop offset="0" stop-color="#22d3ee" stop-opacity="0.55"/><stop offset="1" stop-color="#22d3ee" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="frame"><rect width="900" height="360" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#frame)">
    <rect class="bg" width="900" height="360"/>
    {blob_svg}
    {stars}
  </g>

  <!-- terminal -->
  <rect x="24" y="24" width="540" height="312" rx="12" class="term"/>
  <path d="M24 36a12 12 0 0 1 12-12h516a12 12 0 0 1 12 12v18H24z" class="bar"/>
  <circle cx="44" cy="39" r="5.5" fill="#ff5f57"/><circle cx="62" cy="39" r="5.5" fill="#febc2e"/><circle cx="80" cy="39" r="5.5" fill="#28c840"/>
  <text x="294" y="43" text-anchor="middle" class="mono ttl">kamil@janutoo: ~</text>
  {''.join(lines)}
  {''.join(rot)}
  <text x="{X}" y="316" class="mono t14 ok" opacity="0">$<set attributeName="opacity" to="1" begin="{cursor_at:.2f}s" fill="freeze"/></text>
  <rect x="{X + 2 * cw}" y="303" width="9" height="17" class="cursor" opacity="0">
    <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" begin="{cursor_at:.2f}s" dur="1s" repeatCount="indefinite"/></rect>

  <!-- radar -->
  <circle cx="{cx}" cy="{cy}" r="{r}" class="scope"/>
  {rings}{ticks}
  <line x1="{cx - r}" y1="{cy}" x2="{cx + r}" y2="{cy}" class="ring"/><line x1="{cx}" y1="{cy - r}" x2="{cx}" y2="{cy + r}" class="ring"/>
  <g>
    <path d="M{cx} {cy} L{cx + r} {cy} A{r} {r} 0 0 0 {ex:.1f} {ey:.1f} Z" fill="url(#sweep)"/>
    <line x1="{cx}" y1="{cy}" x2="{cx + r}" y2="{cy}" stroke="#22d3ee" stroke-width="2"/>
    <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="{sweep}s" repeatCount="indefinite"/>
  </g>
  {''.join(blip_svg)}
  <circle cx="{cx}" cy="{cy}" r="3" class="blip"/>
  <text x="{cx}" y="{cy + r + 22}" text-anchor="middle" class="mono ttl">radar --scan ~/stack</text>
</svg>
"""


# ---------------------------------------------------------------- project cards
def card_svg(p: dict, cat_title: str, idx: int) -> str:
    c1, c2 = PALETTE[idx % len(PALETTE)], PALETTE[(idx + 2) % len(PALETTE)]
    lines = textwrap.wrap(p["description"], 50)[:5]
    desc = "".join(f'<text x="28" y="{118 + i * 20}" font-size="13.5" class="mut">{escape(l)}</text>' for i, l in enumerate(lines))
    chips, x = [], 28
    for s in p.get("stack", []):
        w = 32 + len(s) * 7.0
        chips.append(f'<g transform="translate({x},236)"><rect width="{w}" height="24" rx="12" class="chip"/>'
                     f'<circle cx="12" cy="12" r="4" fill="{STACK_COLORS.get(s, c1)}"/>'
                     f'<text x="21" y="16.5" font-size="11.5" class="ink mono">{escape(s)}</text></g>')
        x += w + 8
    cat = re.sub(r"^\W+\s*", "", cat_title)
    d = 0.3 * idx
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="280" viewBox="0 0 440 280" role="img" aria-label="{escape(p['name'])}: {escape(p['description'])}">
  {theme_css('.card { fill: #0d1117; } .chip { fill: #161b22; stroke: #30363d; } .tile { fill: #f8fafc; } .tag { fill: #94a3b8; font-size: 11px; letter-spacing: .5px; }'
             ' @media (prefers-color-scheme: light) { .card { fill: #ffffff; } .chip { fill: #f6f8fa; stroke: #d0d7de; } .tag { fill: #64748b; } }')}
  <defs>
    <linearGradient id="b" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{c1}"/><stop offset="0.5" stop-color="{c2}" stop-opacity="0.15"/><stop offset="1" stop-color="{c1}"/>
      <animateTransform attributeName="gradientTransform" type="rotate" values="0 .5 .5;360 .5 .5" dur="6s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <clipPath id="c"><rect x="2" y="2" width="436" height="276" rx="16"/></clipPath>
  </defs>
  <rect x="1" y="1" width="438" height="278" rx="17" fill="url(#b)"/>
  <rect x="2.5" y="2.5" width="435" height="275" rx="15.5" class="card"/>
  <g clip-path="url(#c)">
    <circle cx="400" cy="30" r="90" fill="{c1}" opacity="0.12"/>
    <rect x="-200" y="0" width="160" height="280" fill="url(#shine)" transform="skewX(-20)">
      <animate attributeName="x" values="-200;640" dur="5s" begin="{d:.1f}s" repeatCount="indefinite"/>
    </rect>
  </g>
  <circle cx="32" cy="36" r="4" fill="#34d399"><animate attributeName="opacity" values="1;0.25;1" dur="1.6s" begin="{d:.1f}s" repeatCount="indefinite"/></circle>
  <text x="44" y="40" class="tag mono">{escape(cat.upper())}</text>
  <text x="28" y="84" font-size="30">{p.get('emoji', '📦')}</text>
  <text x="70" y="82" font-size="22" font-weight="700" class="ink">{escape(p['name'])}</text>
  <text x="412" y="40" text-anchor="end" font-size="13" fill="{c1}" class="mono">→
    <animate attributeName="x" values="408;414;408" dur="1.6s" repeatCount="indefinite"/></text>
  {desc}
  {''.join(chips)}
</svg>
"""


# ---------------------------------------------------------------- Telegram demo (what car-auction-radar does)
def telegram_svg() -> str:
    W, H, D = 900, 450, 12.0
    px0, py0, pw, ph = 320, 12, 260, 426
    sx, sw = px0 + 12, pw - 24  # screen

    def win(a: float, b: float = 11.4) -> str:
        """opacity animation: visible from a to b seconds of the loop."""
        k = [0, a / D, (a + 0.25) / D, b / D, (b + 0.3) / D, 1]
        return (f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{";".join(f"{x:.4f}" for x in k)}" '
                f'dur="{D}s" repeatCount="indefinite"/>')

    def slide(a: float) -> str:
        k = [0, a / D, (a + 0.3) / D, 1]
        return (f'<animateTransform attributeName="transform" type="translate" values="0 18;0 18;0 0;0 0" '
                f'keyTimes="{";".join(f"{x:.4f}" for x in k)}" dur="{D}s" repeatCount="indefinite"/>')

    car = [
        ".....RRRRRR.......",
        "....RWWRWWWR......",
        "...RRWWRWWWRR.....",
        ".RRRRRRRRRRRRRRRR.",
        "RRRRRRRRRRRRRRRRYR",
        "RRRRRRRRRRRRRRRRRR",
        "..KKK.......KKK...",
        "..KGK.......KGK...",
    ]
    colours = {"R": "#f59e0b", "W": "#fde68a", "Y": "#fef08a", "K": "#0f172a", "G": "#64748b"}
    cp = 5
    pix = "".join(f'<rect x="{x * cp}" y="{y * cp}" width="{cp}" height="{cp}" fill="{colours[c]}"/>'
                  for y, row in enumerate(car) for x, c in enumerate(row) if c != ".")
    bx, by, bw = sx + 10, 96, sw - 20  # offer bubble
    img_h = 92
    offer = (
        f'<g opacity="0">{win(2.0)}<g>{slide(2.0)}'
        f'<rect x="{bx}" y="{by}" width="{bw}" height="{img_h + 106}" rx="12" class="bubble"/>'
        f'<rect x="{bx + 6}" y="{by + 6}" width="{bw - 12}" height="{img_h}" rx="8" fill="url(#sky)"/>'
        f'<rect x="{bx + 6}" y="{by + 6 + img_h - 18}" width="{bw - 12}" height="18" fill="#1e293b"/>'
        f'<g transform="translate({bx + bw / 2 - 45},{by + 36})">{pix}</g>'
        f'<text x="{bx + 12}" y="{by + img_h + 30}" font-size="13.5" font-weight="700" class="ink">🚗 2019 Toyota RAV4 XLE</text>'
        f'<text x="{bx + 12}" y="{by + img_h + 52}" font-size="12" class="ink">💵 $9 850 · bid.cars</text>'
        f'<text x="{bx + 12}" y="{by + img_h + 72}" font-size="12" class="ink">🛣️ 61 000 mi · 2.5 · AWD</text>'
        f'<text x="{bx + 12}" y="{by + img_h + 92}" font-size="12" class="ink">⏱️ auction in ~5 h</text>'
        f'<text x="{bx + bw - 10}" y="{by + img_h + 92}" text-anchor="end" font-size="10" class="mut">12:04</text>'
        f'</g></g>')
    btn_y = by + img_h + 114
    bwid = (bw - 8) / 3
    btns = []
    for i, label in enumerate(["🔢 VIN", "🚢 Ship", "🔗 Lot"]):
        x = bx + i * (bwid + 4)
        press = ""
        if i == 0:
            k = [0, 5.0 / D, 5.1 / D, 5.5 / D, 1]
            press = (f'<rect x="{x}" y="{btn_y}" width="{bwid}" height="30" rx="8" class="press" opacity="0">'
                     f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="{";".join(f"{v:.4f}" for v in k)}" dur="{D}s" repeatCount="indefinite"/></rect>'
                     f'<circle cx="{x + bwid / 2}" cy="{btn_y + 15}" r="0" class="ripple">'
                     f'<animate attributeName="r" values="0;0;30;30" keyTimes="0;{5.0 / D:.4f};{5.5 / D:.4f};1" dur="{D}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values="0;0;0.6;0;0" keyTimes="0;{5.0 / D:.4f};{5.05 / D:.4f};{5.5 / D:.4f};1" dur="{D}s" repeatCount="indefinite"/></circle>')
        btns.append(f'<rect x="{x}" y="{btn_y}" width="{bwid}" height="30" rx="8" class="btn"/>{press}'
                    f'<text x="{x + bwid / 2}" y="{btn_y + 19.5}" text-anchor="middle" font-size="11.5" class="btntxt">{label}</text>')
    buttons = f'<g opacity="0">{win(2.6)}{"".join(btns)}</g>'
    # tap cursor
    cx0, cy0 = bx + bwid / 2 + 10, btn_y + 22
    tap = (f'<g opacity="0">{win(4.2, 5.6)}<circle cx="{cx0}" cy="{cy0}" r="9" class="finger"/>'
           f'<animateTransform attributeName="transform" type="translate" values="40 60;40 60;0 0;0 0" '
           f'keyTimes="0;{4.2 / D:.4f};{4.9 / D:.4f};1" dur="{D}s" repeatCount="indefinite"/></g>')
    ry = btn_y + 42
    reply = (f'<g opacity="0">{win(6.0)}<g>{slide(6.0)}'
             f'<rect x="{bx}" y="{ry}" width="{bw}" height="38" rx="12" class="bubble"/>'
             f'<text x="{bx + 12}" y="{ry + 16}" font-size="11.5" class="ink">🔢 VIN decoded: 2.5L I4 · AWD</text>'
             f'<text x="{bx + 12}" y="{ry + 31}" font-size="11" class="mut">engine code, airbags, plant, options</text></g></g>')
    typing = (f'<g opacity="0">{win(0.6, 1.9)}<rect x="{sx + 10}" y="{by}" width="64" height="30" rx="15" class="bubble"/>'
              + "".join(f'<circle cx="{sx + 28 + i * 14}" cy="{by + 15}" r="3.5" class="mut">'
                        f'<animate attributeName="cy" values="{by + 15};{by + 10};{by + 15}" dur="0.9s" begin="{i * 0.15:.2f}s" repeatCount="indefinite"/></circle>'
                        for i in range(3)) + '</g>')
    steps_l = [("1", "scan", "bid.cars · Copart · IAAI", 0.8), ("2", "match", "your filters + VIN decode", 1.4), ("3", "post", "to the right forum topic", 2.0)]
    steps_r = [("4", "on tap", "decoded VIN in one tap", 5.0), ("5", "track", "ship position and ETA", 6.6), ("6", "refresh", "price and time left, 24/7", 8.0)]

    def step(x, y, n, title, sub, t, anchor):
        return (f'<g opacity="0">{win(t)}'
                f'<circle cx="{x}" cy="{y - 5}" r="13" class="num"/><text x="{x}" y="{y}" text-anchor="middle" class="mono numtxt">{n}</text>'
                f'<text x="{x + (22 if anchor == "start" else -22)}" y="{y - 6}" text-anchor="{anchor}" font-size="15" font-weight="700" class="ink">{title}</text>'
                f'<text x="{x + (22 if anchor == "start" else -22)}" y="{y + 12}" text-anchor="{anchor}" font-size="12" class="mono mut">{sub}</text></g>')

    left = "".join(step(290, 130 + i * 90, n, a, b, t, "end") for i, (n, a, b, t) in enumerate(steps_l))
    right = "".join(step(610, 130 + i * 90, n, a, b, t, "start") for i, (n, a, b, t) in enumerate(steps_r))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Demo of car-auction-radar: the bot scans bid.cars, Copart and IAAI, matches filters and posts a car offer to Telegram; tapping VIN shows decoded details.">
  {theme_css('''.phone { fill: #05070d; stroke: #334155; stroke-width: 2; } .screen { fill: #0e1621; } .tbar { fill: #17212b; }
    .bubble { fill: #182533; } .btn { fill: #1f2f3f; } .btntxt { fill: #8ecbff; } .press { fill: #2b5278; } .ripple { fill: #8ecbff; }
    .finger { fill: #ffffff; fill-opacity: .55; stroke: #ffffff; } .num { fill: #22d3ee; fill-opacity: .15; stroke: #22d3ee; } .numtxt { fill: #22d3ee; font-size: 13px; font-weight: 700; }
    .chip { fill: #22d3ee; fill-opacity: .15; stroke: #22d3ee; } .chiptxt { fill: #22d3ee; font-size: 9.5px; }
    @media (prefers-color-scheme: light) { .phone { fill: #0f172a; } .screen { fill: #e6ebee; } .tbar { fill: #ffffff; } .bubble { fill: #ffffff; }
      .btn { fill: #f1f5f9; } .btntxt { fill: #2481cc; } .press { fill: #cfe3f5; } .ripple { fill: #2481cc; }
      .finger { fill: #0f172a; fill-opacity: .25; stroke: #0f172a; } .num { fill: #0891b2; stroke: #0891b2; } .numtxt { fill: #0891b2; }
      .chip { fill: #0891b2; stroke: #0891b2; } .chiptxt { fill: #0891b2; } }''')}
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d4ed8"/><stop offset="1" stop-color="#22d3ee"/></linearGradient>
    <clipPath id="scr"><rect x="{sx}" y="{py0 + 12}" width="{sw}" height="{ph - 24}" rx="24"/></clipPath>
  </defs>
  <rect x="{px0}" y="{py0}" width="{pw}" height="{ph}" rx="36" class="phone"/>
  <g clip-path="url(#scr)">
    <rect x="{sx}" y="{py0 + 12}" width="{sw}" height="{ph - 24}" class="screen"/>
    <rect x="{sx}" y="{py0 + 12}" width="{sw}" height="58" class="tbar"/>
    <circle cx="{sx + 26}" cy="{py0 + 45}" r="15" fill="url(#sky)"/><text x="{sx + 26}" y="{py0 + 50}" text-anchor="middle" font-size="14">🚗</text>
    <text x="{sx + 50}" y="{py0 + 42}" font-size="13" font-weight="700" class="ink">car-auction-radar</text>
    <text x="{sx + 50}" y="{py0 + 58}" font-size="11" class="mut">bot · # SUV topic</text>
    <rect x="{sx + sw - 48}" y="{py0 + 34}" width="38" height="16" rx="8" class="chip"/><text x="{sx + sw - 29}" y="{py0 + 45.5}" text-anchor="middle" class="mono chiptxt">demo</text>
    {typing}{offer}{buttons}{reply}{tap}
  </g>
  <rect x="{px0 + pw / 2 - 40}" y="{py0 + 4}" width="80" height="6" rx="3" fill="#1e293b"/>
  {left}{right}
</svg>
"""


# ---------------------------------------------------------------- footer
def footer_svg() -> str:
    W, H = 900, 230
    stars = "".join(
        f'<circle cx="{(i * 89) % 880 + 10}" cy="{(i * 41) % 210 + 10}" r="{1 + i % 2}" class="star">'
        f'<animate attributeName="opacity" values="0.1;0.9;0.1" dur="{3 + i % 4}s" begin="{(i % 5) * 0.5:.1f}s" repeatCount="indefinite"/></circle>'
        for i in range(22))

    def appear(t: float) -> str:
        return f'<animate attributeName="opacity" from="0" to="1" begin="{t:.2f}s" dur="0.25s" fill="freeze"/>'

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Terminal: exit, logout. Thanks for stopping by!">
  {theme_css('''.star { fill: #ffffff; } .ok { fill: #34d399; } .term { fill: #0b1020; fill-opacity: .85; stroke: #263043; } .bar { fill: #111827; }
    .ttl { fill: #8b949e; font-size: 12px; } .t14 { font-size: 14px; } .cursor { fill: #e6edf3; }
    @media (prefers-color-scheme: light) { .star { fill: #94a3b8; } .ok { fill: #059669; } .term { fill: #ffffff; stroke: #cbd5e1; } .bar { fill: #f1f5f9; }
      .ttl { fill: #475569; } .cursor { fill: #0f172a; } }''')}
  <defs>
    <filter id="fblur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="55"/></filter>
    <linearGradient id="fg" x1="0" y1="0" x2="1" y2="0" spreadMethod="reflect">
      <stop offset="0%" stop-color="#22d3ee"/><stop offset="50%" stop-color="#34d399"/><stop offset="100%" stop-color="#3b82f6"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;1 0" dur="6s" repeatCount="indefinite"/>
    </linearGradient>
    <clipPath id="fframe"><rect width="{W}" height="{H}" rx="18"/></clipPath>
    <clipPath id="typeExit"><rect x="150" y="40" width="0" height="30"><animate attributeName="width" from="0" to="80" begin="0.5s" dur="0.45s" fill="freeze"/></rect></clipPath>
  </defs>
  <g clip-path="url(#fframe)">
    <rect class="bg" width="{W}" height="{H}"/>
    <circle cx="200" cy="200" r="150" fill="#22d3ee" opacity="0.4" filter="url(#fblur)"><animate attributeName="cx" values="200;300;200" dur="15s" repeatCount="indefinite"/></circle>
    <circle cx="700" cy="40" r="150" fill="#34d399" opacity="0.4" filter="url(#fblur)"><animate attributeName="cx" values="700;600;700" dur="18s" repeatCount="indefinite"/></circle>
    {stars}
  </g>
  <rect x="130" y="16" width="640" height="198" rx="12" class="term"/>
  <path d="M130 28a12 12 0 0 1 12-12h616a12 12 0 0 1 12 12v16H130z" class="bar"/>
  <circle cx="150" cy="30" r="5" fill="#ff5f57"/><circle cx="166" cy="30" r="5" fill="#febc2e"/><circle cx="182" cy="30" r="5" fill="#28c840"/>
  <text x="450" y="34" text-anchor="middle" class="mono ttl">kamil@janutoo: ~</text>
  <g clip-path="url(#typeExit)"><text x="152" y="64" class="mono t14"><tspan class="ok">$</tspan> <tspan class="ink">exit</tspan></text></g>
  <text x="152" y="86" class="mono t14 mut" opacity="0">logout{appear(1.2)}</text>
  <text x="450" y="140" text-anchor="middle" font-size="34" font-weight="800" fill="url(#fg)" opacity="0">Thanks for stopping by 👋{appear(1.7)}</text>
  <text x="450" y="172" text-anchor="middle" class="mono t14 mut" opacity="0">Connection to github.com/Janutoo closed.{appear(2.3)}</text>
  <text x="152" y="200" class="mono t14 ok" opacity="0">$<set attributeName="opacity" to="1" begin="2.8s" fill="freeze"/></text>
  <rect x="168" y="188" width="9" height="16" class="cursor" opacity="0">
    <animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" begin="2.8s" dur="1s" repeatCount="indefinite"/></rect>
</svg>
"""


# ---------------------------------------------------------------- container ship: tracked crossing, unload, car drives out
def ship_svg() -> str:
    W, H, D = 900, 240, 14.0
    k = lambda *ts: ";".join(f"{t / D:.4f}" for t in ts)  # noqa: E731
    sea_y, dock_y, dock_x = 168, 176, 700
    # ship (relative coords, waterline at y=0)
    cw, ch = 30, 16
    cols = ["#ef4444", "#3b82f6", "#22d3ee", "#34d399", "#f59e0b", "#a855f7"]
    tgt = (4, 1)  # column, row(0 = lower) of the container that gets unloaded
    boxes = []
    for r in range(2):
        for cidx in range(6):
            if (cidx, r) == tgt:
                continue
            x, y = 46 + cidx * (cw + 2), -10 - (r + 1) * (ch + 1)
            boxes.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="1.5" fill="{cols[(cidx + r * 2) % 6]}"/>'
                         f'<path d="M{x + 7} {y + 2}v{ch - 4}M{x + 15} {y + 2}v{ch - 4}M{x + 23} {y + 2}v{ch - 4}" class="ribs"/>')
    tx, ty = 46 + tgt[0] * (cw + 2), -10 - (tgt[1] + 1) * (ch + 1)

    def container(x, y, doors=False):
        d = ""
        if doors:
            d = (f'<rect x="{x + cw - 1}" y="{y + 1}" width="2" height="{ch - 2}" fill="#0a0d14"/>'
                 f'<g><rect x="{x + cw - 9}" y="{y + 1}" width="8" height="{ch - 2}" fill="#d97706"/>'
                 f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{k(10.4)};{k(10.6)};{k(13.3)};1" dur="{D}s" repeatCount="indefinite"/></g>')
        return (f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="1.5" fill="#f59e0b"/>'
                f'<path d="M{x + 7} {y + 2}v{ch - 4}M{x + 15} {y + 2}v{ch - 4}" class="ribs"/>{d}')

    ship_hidden_tgt = (f'<g>{container(tx, ty)}<animate attributeName="opacity" values="1;1;0;0;1" '
                       f'keyTimes="0;{k(8.3)};{k(8.31)};{k(13.6)};1" dur="{D}s" repeatCount="indefinite"/></g>')
    ship = ('<polygon points="0,-12 250,-12 236,14 14,14" class="hull"/><rect x="0" y="-12" width="250" height="4" fill="#ef4444" opacity=".85"/>'
            '<rect x="8" y="-52" width="28" height="40" rx="2" class="bridge"/>'
            + "".join(f'<rect x="{12 + i * 8}" y="-46" width="5" height="4" fill="#bae6fd"/>' for i in range(3))
            + '<line x1="22" y1="-52" x2="22" y2="-70" class="mast"/>'
            '<circle cx="22" cy="-70" r="3" fill="#22d3ee"/>'
            '<circle cx="22" cy="-70" r="3" fill="none" stroke="#22d3ee" stroke-width="1.5">'
            '<animate attributeName="r" values="3;22" dur="1.4s" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="0.9;0" dur="1.4s" repeatCount="indefinite"/></circle>'
            + "".join(boxes) + ship_hidden_tgt)
    sx_end = 440
    ship_g = ('<g><animateTransform attributeName="transform" type="translate" '
              f'values="-270 {sea_y};{sx_end} {sea_y};{sx_end} {sea_y}" keyTimes="0;{k(7)};1" '
              f'calcMode="spline" keySplines="0.3 0 0.4 1;0 0 1 1" dur="{D}s" repeatCount="indefinite"/>'
              f'<g>{ship}<animateTransform attributeName="transform" type="translate" values="0 0;0 2;0 0" dur="2.2s" repeatCount="indefinite"/></g></g>')
    # crane
    gx = sx_end + tx + cw / 2          # container centre over the ship
    gy_ship = sea_y + ty               # container top on the ship
    dock_cx = 800
    gy_dock = dock_y - ch
    boom_y = 44
    hook_rest = boom_y + 12
    xs = f"{dock_cx};{dock_cx};{gx};{gx};{gx};{dock_cx};{dock_cx};{dock_cx};{dock_cx}"
    xk = k(0, 7, 7.8, 8.3, 8.8, 9.6, 10.1, 10.6, 14)
    ys = f"{hook_rest};{hook_rest};{hook_rest};{gy_ship};{hook_rest + 20};{hook_rest + 20};{gy_dock};{hook_rest};{hook_rest}"
    trolley = (f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(f"{v} 0" for v in xs.split(";"))}" keyTimes="{xk}" dur="{D}s" repeatCount="indefinite"/>'
               f'<rect x="-10" y="{boom_y - 3}" width="20" height="8" rx="2" class="crane"/>'
               f'<line x1="-6" y1="{boom_y + 5}" x2="-6" y2="{hook_rest}" class="cable"><animate attributeName="y2" values="{ys}" keyTimes="{xk}" dur="{D}s" repeatCount="indefinite"/></line>'
               f'<line x1="6" y1="{boom_y + 5}" x2="6" y2="{hook_rest}" class="cable"><animate attributeName="y2" values="{ys}" keyTimes="{xk}" dur="{D}s" repeatCount="indefinite"/></line>'
               f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(8.3)};{k(8.31)};{k(10.1)};{k(10.11)};1" dur="{D}s" repeatCount="indefinite"/>'
               f'<g>{container(-cw / 2, 0)}<animateTransform attributeName="transform" type="translate" values="{";".join(f"0 {v}" for v in ys.split(";"))}" keyTimes="{xk}" dur="{D}s" repeatCount="indefinite"/></g></g></g>')
    crane = (f'<rect x="752" y="{boom_y}" width="10" height="{dock_y - boom_y}" class="crane"/><rect x="846" y="{boom_y}" width="10" height="{dock_y - boom_y}" class="crane"/>'
             f'<path d="M757 {boom_y + 20}L851 {dock_y - 10}M851 {boom_y + 20}L757 {dock_y - 10}" class="truss"/>'
             f'<rect x="{gx - 40}" y="{boom_y - 8}" width="{890 - gx + 40}" height="8" class="crane"/>'
             f'<path d="M757 {boom_y - 8}L805 {boom_y - 34}L851 {boom_y - 8}" class="truss"/>{trolley}')
    dock_box = (f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(10.1)};{k(10.11)};{k(13.3)};{k(13.6)};1" dur="{D}s" repeatCount="indefinite"/>'
                f'{container(dock_cx - cw / 2, gy_dock, doors=True)}</g>')
    # car (pixel) drives out of the container
    car = [".RRRR...", "RWRWWR..", "RRRRRRRY", ".K....K."]
    pc = {"R": "#22d3ee", "W": "#bae6fd", "Y": "#fde047", "K": "#0f172a"}
    p = 3.6
    car_px = "".join(f'<rect x="{x * p:.1f}" y="{y * p:.1f}" width="{p}" height="{p}" fill="{pc[c]}"/>'
                     for y, row in enumerate(car) for x, c in enumerate(row) if c != ".")
    car_g = (f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(10.6)};{k(10.7)};{k(12.8)};{k(12.9)};1" dur="{D}s" repeatCount="indefinite"/>'
             f'<g><animateTransform attributeName="transform" type="translate" values="{dock_cx - 14} {dock_y - 13};{dock_cx - 14} {dock_y - 13};{dock_cx + 6} {dock_y - 13};920 {dock_y - 13};920 {dock_y - 13}" '
             f'keyTimes="0;{k(10.6)};{k(11.1)};{k(12.8)};1" dur="{D}s" repeatCount="indefinite"/>{car_px}</g></g>')
    waves = "".join(
        f'<path d="M0 {sea_y + 14 + i * 16} ' + " ".join("q 15 -5 30 0 t 30 0" for _ in range(17)) + f'" class="wave" opacity="{0.5 - i * 0.12:.2f}">'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;-60 0" dur="{3 + i}s" repeatCount="indefinite"/></path>'
        for i in range(4))
    hud_lines = [(0, 2.2, "ETA 14 days · mid-Atlantic"), (2.2, 4.4, "ETA 6 days · on route"), (4.4, 7, "ETA 1 day · approaching port"),
                 (7, 10.6, "arrived · unloading container"), (10.6, 13.6, "unloaded · car ready for pickup 🚗")]
    hud = "".join(
        f'<text x="40" y="58" class="mono hud" opacity="0">{escape(t)}'
        f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(max(a, 0.001))};{k(a + 0.15)};{k(b - 0.1)};{k(b)};1" dur="{D}s" repeatCount="indefinite"/></text>'
        for a, b, t in hud_lines)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="A container ship sails from the US to an EU port while the bot tracks its position and ETA; a crane unloads a container and a car drives out of it.">
  {theme_css('''.sea { fill: #0b2a3f; } .wave { fill: none; stroke: #38bdf8; stroke-width: 1.5; } .hull { fill: #1e293b; stroke: #334155; } .bridge { fill: #e2e8f0; }
    .mast { stroke: #94a3b8; stroke-width: 2; } .ribs { stroke: #000; stroke-opacity: .25; stroke-width: 1; } .crane { fill: #f59e0b; } .truss { fill: none; stroke: #f59e0b; stroke-width: 2.5; }
    .cable { stroke: #cbd5e1; stroke-width: 1.2; } .dock { fill: #334155; } .route { stroke: #22d3ee; stroke-opacity: .6; stroke-width: 1.5; stroke-dasharray: 3 6; fill: none; }
    .hud { fill: #22d3ee; font-size: 13px; } .hudbox { fill: #0b1020; fill-opacity: .8; stroke: #263043; } .lbl { fill: #8b949e; font-size: 11px; }
    @media (prefers-color-scheme: light) { .sea { fill: #bae6fd; } .wave { stroke: #0284c7; } .hull { fill: #334155; } .dock { fill: #94a3b8; }
      .hud { fill: #0e7490; } .hudbox { fill: #ffffff; stroke: #cbd5e1; } .lbl { fill: #475569; } .route { stroke: #0891b2; } .cable { stroke: #475569; } }''')}
  <rect x="0" y="{sea_y + 2}" width="{dock_x}" height="{H - sea_y - 2}" class="sea"/>
  {waves}
  <path d="M20 {sea_y - 40} C 220 {sea_y - 80}, 480 {sea_y - 80}, 640 {sea_y - 50}" class="route">
    <animate attributeName="stroke-dashoffset" from="18" to="0" dur="1s" repeatCount="indefinite"/></path>
  <text x="20" y="{sea_y - 48}" class="mono lbl">US port</text>
  <text x="{dock_x + 10}" y="{H - 16}" class="mono lbl">EU port</text>
  <rect x="{dock_x}" y="{dock_y}" width="{W - dock_x}" height="{H - dock_y}" class="dock"/>
  {ship_g}
  {crane}
  {dock_box}
  {car_g}
  <rect x="24" y="30" width="300" height="40" rx="8" class="hudbox"/>
  <text x="40" y="44" class="mono lbl">🚢 /ship · AIS tracking</text>
  {hud}
</svg>
"""


def projects_section(write: bool = True) -> str:
    titles = {c["id"]: c["title"] for c in DATA["categories"]}
    order = {c["id"]: i for i, c in enumerate(DATA["categories"])}
    live = sorted((p for p in DATA["projects"] if p.get("status") != "soon" and not p.get("spotlight")),
                  key=lambda p: (order[p["category"]], not p.get("featured")))
    soon = [p for p in DATA["projects"] if p.get("status") == "soon"]
    (ASSETS / "cards").mkdir(parents=True, exist_ok=True)
    cells = []
    for i, p in enumerate(live):
        name = slug(p["name"])
        if write:
            (ASSETS / "cards" / f"{name}.svg").write_text(card_svg(p, titles[p["category"]], i), encoding="utf-8")
        img = f'<img src="{RAW}/cards/{name}.svg" alt="{escape(p["name"])}" width="100%" />'
        cells.append(f'<a href="{escape(p["url"])}">{img}</a>' if p.get("url") else img)
    rows = []
    for i in range(0, len(cells), 2):
        pair = cells[i:i + 2] + ([""] if len(cells[i:i + 2]) == 1 else [])
        rows.append("  <tr>\n" + "\n".join(f'    <td width="50%">{c}</td>' for c in pair) + "\n  </tr>")
    counts = " · ".join(
        f"{escape(titles[c['id']])} <b>{sum(1 for p in live if p['category'] == c['id'])}</b>"
        for c in DATA["categories"] if any(p["category"] == c["id"] for p in live))
    out = f'<p align="center">{counts}</p>\n\n<table>\n' + "\n".join(rows) + "\n</table>\n"
    if soon:
        items = " · ".join(f'{p.get("emoji", "📦")} <b>{escape(p["name"])}</b>' for p in soon)
        out += f'\n<p align="center">🔜 <b>Coming soon:</b> {items}</p>\n'
    return out


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    for old in (ASSETS / "cards").glob("*.svg") if (ASSETS / "cards").exists() else []:
        old.unlink()
    (ASSETS / "hero.svg").write_text(hero_svg(), encoding="utf-8")
    (ASSETS / "stack.svg").write_text(stack_svg(), encoding="utf-8")
    (ASSETS / "telegram.svg").write_text(telegram_svg(), encoding="utf-8")
    (ASSETS / "footer.svg").write_text(footer_svg(), encoding="utf-8")
    (ASSETS / "ship.svg").write_text(ship_svg(), encoding="utf-8")
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    new = re.sub(r"(<!-- PROJECTS:START -->\n).*?(<!-- PROJECTS:END -->)",
                 lambda m: m.group(1) + projects_section() + m.group(2), text, flags=re.S)
    readme.write_text(new, encoding="utf-8")
    print("updated assets/ and README.md")


if __name__ == "__main__":
    main()
