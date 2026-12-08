#!/usr/bin/env python3
"""Generate the live profile cards (SVG) for the profile README.

Reads only PUBLIC data of the profile owner through the GitHub GraphQL API and writes:
  dist/stats.svg           stats, top languages and latest public activity
  dist/calendar.svg        the contribution calendar that tilts into a 3D city and back
Runs daily in GitHub Actions and publishes to the `output` branch.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "Janutoo")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount weekday date } }
      }
      totalCommitContributions
      totalPullRequestContributions
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    recent: repositories(first: 4, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes { name pushedAt }
    }
  }
}
"""


def fetch() -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def ago(iso: str, now: datetime) -> str:
    d = now - datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if d.days >= 1:
        return f"{d.days}d ago"
    h = d.seconds // 3600
    return f"{h}h ago" if h else "just now"


def build(u: dict, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    repos = u["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    langs: dict[str, list] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            name, color = e["node"]["name"], e["node"]["color"] or "#8b949e"
            langs.setdefault(name, [0, color])[0] += e["size"]
    total = sum(v[0] for v in langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:5]
    cc = u["contributionsCollection"]
    stats = [
        ("Contributions (last year)", cc["contributionCalendar"]["totalContributions"]),
        ("Commits", cc["totalCommitContributions"]),
        ("Pull requests", cc["totalPullRequestContributions"]),
        ("Public repos", u["repositories"]["totalCount"]),
        ("Stars", stars),
    ]

    rows = []
    for i, (label, value) in enumerate(stats):
        y = 78 + i * 30
        d = 0.2 + i * 0.25
        rows.append(
            f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.6s" begin="{d:.2f}s" fill="freeze"/>'
            f'<text class="mono muted" x="32" y="{y}">{escape(label)}</text>'
            f'<text class="mono val" x="330" y="{y}" text-anchor="end">{value}</text></g>'
        )

    bars = []
    for i, (name, (size, color)) in enumerate(top):
        pct = size / total * 100
        y = 78 + i * 30
        w = max(4, round(pct * 2.2))
        d = 0.4 + i * 0.25
        bars.append(
            f'<text class="mono muted" x="380" y="{y}">{escape(name)}</text>'
            f'<rect class="track" x="500" y="{y - 11}" width="220" height="12" rx="6"/>'
            f'<rect x="500" y="{y - 11}" width="{w}" height="12" rx="6" fill="{color}">'
            f'<animate attributeName="width" from="0" to="{w}" dur="1.2s" begin="{d:.2f}s" fill="freeze"/></rect>'
            f'<text class="mono val" x="790" y="{y}" text-anchor="end">{pct:.1f}%</text>'
        )

    log = []
    for i, r in enumerate(u.get("recent", {}).get("nodes", [])[:4]):
        y = 268 + i * 24
        d = 1.2 + i * 0.3
        log.append(
            f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur="0.6s" begin="{d:.2f}s" fill="freeze"/>'
            f'<text class="mono ok" x="32" y="{y}">●</text>'
            f'<text class="mono val" x="52" y="{y}">{escape(r["name"])}</text>'
            f'<text class="mono muted" x="790" y="{y}" text-anchor="end">pushed {ago(r["pushedAt"], now)}</text></g>')
    stamp = now.strftime("%Y-%m-%d %H:%M UTC")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="820" height="370" viewBox="0 0 820 370" role="img" aria-label="GitHub stats of {escape(USER)}">
  <style>
    .bg {{ fill: #0a0d14; stroke: #1f2937; }}
    .mono {{ font-family: 'Fira Code', Consolas, monospace; font-size: 14px; }}
    .title {{ fill: #22d3ee; font-size: 16px; font-weight: 700; }}
    .muted {{ fill: #8b949e; }}
    .val {{ fill: #e6edf3; font-weight: 700; }}
    .track {{ fill: #1f2a3a; }}
    .ok {{ fill: #3fb950; font-size: 11px; }} .small {{ font-size: 11px; }} .sep {{ stroke: #1f2937; }}
    @media (prefers-color-scheme: light) {{
      .bg {{ fill: #ffffff; stroke: #d0d7de; }}
      .muted {{ fill: #57606a; }} .val {{ fill: #1f2328; }} .track {{ fill: #eaeef2; }} .sep {{ stroke: #d0d7de; }} .ok {{ fill: #1a7f37; }}
    }}
  </style>
  <rect class="bg" x="0.5" y="0.5" width="819" height="369" rx="12"/>
  <line class="sep" x1="32" y1="222" x2="788" y2="222"/>
  <text class="mono title" x="32" y="246">❯ tail -f activity.log</text>
  <text class="mono muted small" x="788" y="246" text-anchor="end">last scan {stamp}</text>
  <text class="mono title" x="32" y="40">❯ stats --user {escape(USER)}</text>
  <text class="mono title" x="380" y="40">❯ top languages</text>
  {''.join(rows)}
  {''.join(bars)}
  {''.join(log)}
</svg>
"""


def calendar(u: dict) -> str:
    """Contribution calendar that tilts into an isometric city and back, in a loop.
    0-4 s: classic calendar with a scan line; 4-5.5 s: tilt; towers rise, hold, sink; 11-12.5 s: back to the calendar."""
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-53:]
    counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    top = max(counts) if counts else 0
    D = 14.0
    k = lambda *ts: ";".join(f"{t / D:.4f}" for t in ts)  # noqa: E731
    W, H = 820, 430
    cs, step, x0, y0 = 11, 14, 60, 214            # flat calendar
    ux, uy, vx, vy, f = 10.5, -2.6, 7.0, 4.2, 0.8  # isometric city
    ox, oy = 150, 392
    cells = []
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            c, di = d["contributionCount"], d["weekday"]
            lvl = 0 if c == 0 or not top else min(4, 1 + int(3.999 * c / top))
            fx, fy = x0 + wi * step, y0 + di * step
            bx, by = ox + wi * ux + di * vx, oy + wi * uy + di * vy
            h = 2 if c == 0 else 6 + 84 * c / top
            A, B, C, Dp = (0, 0), (ux * f, uy * f), (ux * f + vx * f, uy * f + vy * f), (vx * f, vy * f)
            up = lambda pt: (pt[0], pt[1] - h)  # noqa: E731
            poly = lambda pts: " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)  # noqa: E731
            faces = (f'<polygon class="s{lvl}" points="{poly([Dp, C, up(C), up(Dp)])}"/>'
                     f'<polygon class="r{lvl}" points="{poly([B, C, up(C), up(B)])}"/>'
                     f'<polygon class="t{lvl}" points="{poly([up(A), up(B), up(C), up(Dp)])}"/>')
            rise = 5.6 + wi * 0.04
            grow = "" if c == 0 else (
                f'<animateTransform attributeName="transform" type="scale" values="1 0.03;1 0.03;1 1;1 1;1 0.03;1 0.03" '
                f'keyTimes="0;{k(5.5)};{k(rise + 0.5)};{k(10)};{k(11)};1" dur="{D}s" repeatCount="indefinite"/>')
            scan_t = 0.3 + 3.4 * wi / max(len(weeks) - 1, 1)
            flash = "" if c == 0 else (
                f'<rect width="{cs}" height="{cs}" rx="2.5" class="flash" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;0.9;0;0" keyTimes="0;{k(scan_t)};{k(scan_t + 0.05)};{k(scan_t + 0.5)};1" dur="{D}s" repeatCount="indefinite"/></rect>')
            cells.append((di, -wi,
                f'<g><animateTransform attributeName="transform" type="translate" '
                f'values="{fx} {fy};{fx} {fy};{bx:.1f} {by:.1f};{bx:.1f} {by:.1f};{fx} {fy};{fx} {fy}" '
                f'keyTimes="0;{k(4)};{k(5.5)};{k(11)};{k(12.5)};1" dur="{D}s" repeatCount="indefinite"/>'
                f'<g><animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;{k(4.2)};{k(5)};{k(11.5)};{k(12.3)};1" dur="{D}s" repeatCount="indefinite"/>'
                f'<rect width="{cs}" height="{cs}" rx="2.5" class="l{lvl}"><title>{c} on {d["date"]}</title></rect>{flash}</g>'
                f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(4.5)};{k(5.3)};{k(11.2)};{k(12)};1" dur="{D}s" repeatCount="indefinite"/>'
                f'<g>{faces}{grow}</g></g></g>'))
    cells.sort(key=lambda t: (t[0], t[1]))
    months, last_m, last_wi = [], None, -9
    for wi, w in enumerate(weeks):
        m = w["contributionDays"][0]["date"][:7]
        if m != last_m:
            if wi - last_wi >= 3 and wi < len(weeks) - 2:
                name = datetime.strptime(m, "%Y-%m").strftime("%b")
                months.append(f'<text class="mono tiny muted" x="{x0 + wi * step}" y="{y0 - 10}">{name}</text>')
                last_wi = wi
            last_m = m
    days = "".join(f'<text class="mono tiny muted" x="{x0 - 10}" y="{y0 + i * step + 9}" text-anchor="end">{n}</text>'
                   for i, n in ((1, "Mon"), (3, "Wed"), (5, "Fri")))
    gw = len(weeks) * step
    lx = x0 + gw - 5 * step - 36
    legend = (f'<text class="mono tiny muted" x="{lx - 8}" y="{y0 + 7 * step + 22}" text-anchor="end">less</text>'
              + "".join(f'<rect x="{lx + i * step}" y="{y0 + 7 * step + 13}" width="{cs}" height="{cs}" rx="2.5" class="l{i}"/>' for i in range(5))
              + f'<text class="mono tiny muted" x="{lx + 5 * step + 4}" y="{y0 + 7 * step + 22}">more</text>')
    flat_ui = (f'<g><animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;{k(3.9)};{k(4.3)};{k(12.2)};{k(12.8)};1" dur="{D}s" repeatCount="indefinite"/>'
               f'{"".join(months)}{days}{legend}</g>')
    scan = (f'<rect y="{y0 - 4}" width="{step + 4}" height="{7 * step + 4}" rx="4" class="scan" opacity="0">'
            f'<animate attributeName="x" values="{x0 - 4};{x0 - 4};{x0 + gw - step};{x0 + gw - step}" keyTimes="0;{k(0.3)};{k(3.7)};1" dur="{D}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(0.2)};{k(0.4)};{k(3.6)};{k(3.9)};1" dur="{D}s" repeatCount="indefinite"/></rect>')
    mode = (f'<text class="mono tiny accent" x="{W - 32}" y="46" text-anchor="end">calendar'
            f'<animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;{k(4)};{k(4.3)};{k(12.2)};{k(12.5)};1" dur="{D}s" repeatCount="indefinite"/></text>'
            f'<text class="mono tiny accent" x="{W - 32}" y="46" text-anchor="end" opacity="0">city view'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(4.3)};{k(4.6)};{k(11.9)};{k(12.2)};1" dur="{D}s" repeatCount="indefinite"/></text>')
    total = cal["totalContributions"]
    active = sum(1 for c in counts if c)
    streak = cur = 0
    for c in counts:
        cur = cur + 1 if c else 0
        streak = max(streak, cur)
    best_week = max((sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks), default=0)
    stats = [("contributions", total), ("active days", active), ("longest streak", f"{streak} d"),
             ("busiest week", best_week), ("best day", max(counts, default=0))]
    stat_svg = "".join(
        f'<text class="mono muted" x="{32 + i * 154}" y="88">{escape(lbl)}</text>'
        f'<text class="mono val" x="{32 + i * 154}" y="116">{escape(str(val))}</text>' for i, (lbl, val) in enumerate(stats))
    shades = {0: ("#1c2533", "#141b26", "#10161f"), 1: ("#0e4429", "#0a3520", "#082a19"), 2: ("#006d32", "#005526", "#00441f"),
              3: ("#26a641", "#1d8233", "#176a29"), 4: ("#39d353", "#2cab42", "#238a35")}
    light = {0: ("#ebedf0", "#d8dce1", "#c9ced5"), 1: ("#9be9a8", "#7fcf8d", "#6bb879"), 2: ("#40c463", "#33a552", "#2a8a44"),
             3: ("#30a14e", "#26843f", "#1f6c34"), 4: ("#216e39", "#1a582e", "#154825")}
    css = " ".join(f".l{l} {{ fill: {a}; }} .t{l} {{ fill: {a}; }} .r{l} {{ fill: {b}; }} .s{l} {{ fill: {c}; }}" for l, (a, b, c) in shades.items())
    css_l = " ".join(f".l{l} {{ fill: {a}; }} .t{l} {{ fill: {a}; }} .r{l} {{ fill: {b}; }} .s{l} {{ fill: {c}; }}" for l, (a, b, c) in light.items())
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contribution calendar of {escape(USER)} that turns into a 3D city: {total} contributions in the last year, {active} active days, longest streak {streak} days">
  <style>
    .bg {{ fill: #0a0d14; stroke: #1f2937; }} {css}
    .mono {{ font-family: 'Fira Code', Consolas, monospace; font-size: 13px; }} .tiny {{ font-size: 10.5px; }}
    .title {{ fill: #22d3ee; font-size: 15px; font-weight: 700; }} .muted {{ fill: #8b949e; }} .val {{ fill: #f0f6fc; font-weight: 700; font-size: 22px; }}
    .accent {{ fill: #22d3ee; font-size: 12px; }} .scan {{ fill: #22d3ee; fill-opacity: .12; stroke: #22d3ee; stroke-opacity: .7; }} .flash {{ fill: #a7f3d0; }}
    @media (prefers-color-scheme: light) {{ .bg {{ fill: #ffffff; stroke: #e2e8f0; }} {css_l}
      .muted {{ fill: #57606a; }} .val {{ fill: #0f172a; }} .title {{ fill: #0e7490; }} .accent {{ fill: #0e7490; }} .scan {{ fill: #0891b2; stroke: #0891b2; }} .flash {{ fill: #ffffff; }} }}
  </style>
  <rect class="bg" x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14"/>
  <text class="mono title" x="32" y="46"><tspan class="muted">$</tspan> git log --since="1 year ago" --graph</text>
  {mode}
  {stat_svg}
  {flat_ui}
  {''.join(t[2] for t in cells)}
  {scan}
</svg>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    u = fetch()
    (OUT_DIR / "stats.svg").write_text(build(u), encoding="utf-8")
    (OUT_DIR / "calendar.svg").write_text(calendar(u), encoding="utf-8")
    print(f"wrote stats.svg and calendar.svg to {OUT_DIR}")


if __name__ == "__main__":
    main()
