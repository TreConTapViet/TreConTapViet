"""Turn the GitHub contribution calendar into orbits around a small black hole.

One character = one contribution. One orbit = one active day, newest closest to the centre.
  In the workflow:  GITHUB_TOKEN=... python orbit.py <login>
  Offline preview:  python orbit.py --counts counts.json      ({"2026-12-01": 3, ...})
"""
import datetime as dt
import json
import math
import os
import pathlib
import random
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
ORBITS, ROWS, MAX_PER_ORBIT = 10, 6, 28
W, H, CX, CY, TILT, FLAT, CORE = 760, 320, 215, 160, -13, 0.36, 27
HOT, WARM, COLD = (255, 246, 228), (255, 168, 84), (150, 66, 28)
QUERY = """query($login:String!){user(login:$login){createdAt contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com/graphql", body, headers), timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors'][0]['message']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"]}


def colour(t):
    a, b, k = (HOT, WARM, t * 2) if t < 0.5 else (WARM, COLD, t * 2 - 1)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def label(day):
    d = dt.date.fromisoformat(day)
    return f"{d:%b} {d.day:>2}"


def ellipse(rx, ry):
    """Closed path from the left end, through the front (bottom), right end and back."""
    return f"M{-rx:.1f} 0A{rx:.1f} {ry:.1f} 0 0 0 {rx:.1f} 0A{rx:.1f} {ry:.1f} 0 0 0 {-rx:.1f} 0"


def draw(counts, moving):
    rnd = random.Random(7)
    days = sorted(counts, reverse=True)[:ORBITS]
    total, busiest = sum(counts.values()), sorted(counts, key=lambda d: (-counts[d], d))[:ROWS]
    out, lines = [], []
    step = 145 / max(1, len(days) - 1) if len(days) > 1 else 0
    for i, day in enumerate(days):
        rx = 50 + step * i
        ry, tone = rx * FLAT, colour(i / max(1, len(days) - 1))
        seconds, n = 11 * (rx / 50) ** 1.1, min(counts[day], MAX_PER_ORBIT)
        path = ellipse(rx, ry)
        hidden = 0 if ry < CORE else 0.28                       # inner orbits pass behind the core
        lines.append(f'<path d="{path}" fill="none" stroke="{tone}" stroke-opacity=".13"/>')
        start = rnd.random()
        for j in range(n):
            at = (start + j / n) % 1
            a = math.pi - at * 2 * math.pi
            x, y = rx * math.cos(a), ry * math.sin(a) * 1
            front = 0.64 + 0.36 * math.sin(a)
            if not moving:
                shown = front if not (hidden == 0 and y < 0 and abs(x) < CORE) else 0
                out.append(f'<text x="{x:.1f}" y="{y + 4.5:.1f}" fill="{tone}" opacity="{shown:.2f}">{rnd.choice("#@%*+")}</text>')
                continue
            begin = f"-{at * seconds:.2f}s"
            out.append(
                f'<text y="4.5" fill="{tone}">{rnd.choice("#@%*+")}'
                f'<animateMotion dur="{seconds:.1f}s" begin="{begin}" repeatCount="indefinite" path="{path}"/>'
                f'<animate attributeName="opacity" dur="{seconds:.1f}s" begin="{begin}" repeatCount="indefinite" '
                f'values=".6;1;.6;{hidden};.6" keyTimes="0;.25;.5;.75;1"/></text>'
            )
    top = max(counts.values(), default=1)
    rows = []
    for i, day in enumerate(busiest):
        bar = "#" * max(1, round(counts[day] / top * 17))
        fade = f' class="in" style="animation-delay:{0.25 + i * 0.12:.2f}s"' if moving else ""
        rows.append(
            f'<g transform="translate(440 {158 + i * 24})"><g{fade}><text class="dim">{label(day)}</text>'
            f'<text x="64" fill="{colour(i / ROWS * 0.8)}">{bar}</text><text x="294" text-anchor="end" class="ink">{counts[day]}</text></g></g>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace" font-size="14" font-weight="600" xml:space="preserve">
<title>{total} GitHub contributions in the last year, drawn as characters orbiting a black hole</title>
<style>.ink{{fill:#f4efe6}}.dim{{fill:#a39a8d}}.big{{font-size:52px;fill:#fff}}.in{{animation:in .7s cubic-bezier(.2,.7,.2,1) both}}@keyframes in{{from{{opacity:.35;transform:translateX(-8px)}}}}</style>
<defs><radialGradient id="g"><stop offset=".45" stop-color="#ffb066" stop-opacity=".55"/><stop offset="1" stop-color="#ff7a2e" stop-opacity="0"/></radialGradient></defs>
<rect width="{W}" height="{H}" rx="6" fill="#040304"/>
<g transform="translate({CX} {CY}) rotate({TILT})" text-anchor="middle">{"".join(lines)}<circle r="62" fill="url(#g)"/><circle r="{CORE}" fill="#000" stroke="#ffe2bd" stroke-width="1.5"/>
{chr(10).join(out)}
</g>
<text x="440" y="92" class="big">{total}</text><text x="{440 + 32 * len(str(total)) + 14}" y="74" class="ink">contributions</text><text x="{440 + 32 * len(str(total)) + 14}" y="92" class="dim">in the last year</text>
<text x="440" y="128" class="dim">Busiest days</text>
{chr(10).join(rows)}
</svg>
"""


def main():
    counts = json.loads(pathlib.Path(sys.argv[2]).read_text()) if sys.argv[1] == "--counts" else fetch(sys.argv[1])
    counts = dict(sorted(counts.items()))
    (ROOT / "assets/contributions.svg").write_text(draw(counts, True), encoding="utf-8")
    (ROOT / "assets/contributions-still.svg").write_text(draw(counts, False), encoding="utf-8")
    (ROOT / "docs/contributions.json").write_text(json.dumps(counts, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
