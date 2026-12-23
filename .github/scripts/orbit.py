"""Turn the GitHub contribution calendar into orbits around a small black hole.

One character = one contribution. One orbit = one active day, newest closest to the centre.
There are two systems: GitHub contributions, and work with Claude Code. The second one counts prompts sent by
tools/claude-activity.mjs, or commits with a "Co-Authored-By: Claude" line until that hook is installed.
A day that beats every earlier day is announced as a new record for a week.
  In the workflow:  GITHUB_TOKEN=... python orbit.py <login>
  Offline preview:  python orbit.py --data data.json   ({"github": {"2026-12-01": 3}, "claude": {...}, "prompts": {"machine": {...}}})
"""
import datetime as dt
import json
import math
import os
import pathlib
import random
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
ORBITS, ROWS, MAX_PER_ORBIT, RECORD_DAYS = 10, 5, 28, 7
VIETNAM = dt.timezone(dt.timedelta(hours=7))
W, H, CX, CY, TILT, FLAT, CORE = 760, 320, 215, 160, -13, 0.36, 27
GREEN = ((236, 255, 239), (86, 211, 100), (24, 104, 48))
AMBER = ((255, 246, 228), (255, 168, 84), (150, 66, 28))
CLAUDE = re.compile(r"^co-authored-by:.*(claude|anthropic)", re.I | re.M)
QUERY = """query($login:String!){user(login:$login){createdAt contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def call(url, body=None):
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    request = urllib.request.Request("https://api.github.com/" + url, body and json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=30) as r:
        return json.load(r)


def fetch_github(login):
    data = call("graphql", {"query": QUERY, "variables": {"login": login}})
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors'][0]['message']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"]}


def fetch_claude(login, since):
    """Count the owner's commits co-authored with Claude, across their public repositories."""
    seen, counts = set(), {}
    for repo in call(f"users/{login}/repos?per_page=100&type=owner"):
        if repo["fork"]:
            continue
        for page in range(1, 11):
            try:
                commits = call(f"repos/{repo['full_name']}/commits?author={login}&since={since}T00:00:00Z&per_page=100&page={page}")
            except urllib.error.HTTPError as error:
                if error.code == 409:  # the repository is still empty
                    break
                raise
            for c in commits:
                if c["sha"] in seen or not CLAUDE.search(c["commit"]["message"]):
                    continue
                seen.add(c["sha"])
                day = dt.datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00")).astimezone(VIETNAM).date().isoformat()
                counts[day] = counts.get(day, 0) + 1
            if len(commits) < 100:
                break
    return counts


def headline(counts, today):
    """Return (text, is_new_record) for the line under the list."""
    if not counts:
        return "", False
    best = max(counts, key=lambda d: (counts[d], -dt.date.fromisoformat(d).toordinal()))  # first day to reach the top
    before = max((n for d, n in counts.items() if d < best), default=0)
    if before and (today - dt.date.fromisoformat(best)).days < RECORD_DAYS:
        return f"New record: {counts[best]} on {label(best, False)}, was {before}", True
    day, streak = today if today.isoformat() in counts else today - dt.timedelta(days=1), 0
    while day.isoformat() in counts:
        streak, day = streak + 1, day - dt.timedelta(days=1)
    if streak >= 3:
        return f"{streak}-day streak. Record: {counts[best]} in a day", False
    return f"Record to beat: {counts[best]} on {label(best, False)}", False


def colour(palette, t):
    hot, warm, cold = palette
    a, b, k = (hot, warm, t * 2) if t < 0.5 else (warm, cold, t * 2 - 1)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def label(day, pad=True):
    d = dt.date.fromisoformat(day)
    return f"{d:%b} {d.day:>2}" if pad else f"{d:%b} {d.day}"


def ellipse(rx, ry):
    """Closed path from the left end, through the front (bottom), right end and back."""
    return f"M{-rx:.1f} 0A{rx:.1f} {ry:.1f} 0 0 0 {rx:.1f} 0A{rx:.1f} {ry:.1f} 0 0 0 {-rx:.1f} 0"


def draw(counts, palette, unit, source, note, today, moving):
    rnd = random.Random(7)
    news, record = headline(counts, today)
    pulse = '<animate attributeName="r" values="62;104;62" dur="3.6s" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .2 1;.4 0 .2 1" repeatCount="indefinite"/>' if record and moving else ""
    days = sorted(counts, reverse=True)[:ORBITS]
    total, busiest = sum(counts.values()), sorted(counts, key=lambda d: (-counts[d], d))[:ROWS]
    out, lines = [], []
    step = 145 / max(1, len(days) - 1) if len(days) > 1 else 0
    for i, day in enumerate(days):
        rx = 50 + step * i
        ry, tone = rx * FLAT, colour(palette, i / max(1, len(days) - 1))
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
    top, warm, rim = max(counts.values(), default=1), colour(palette, 0.5), colour(palette, 0.12)
    rows = []
    for i, day in enumerate(busiest):
        bar = "#" * max(1, round(counts[day] / top * 17))
        fade = f' class="in" style="animation-delay:{0.25 + i * 0.12:.2f}s"' if moving else ""
        rows.append(
            f'<g transform="translate(440 {170 + i * 23})"><g{fade}><text class="dim">{label(day)}</text>'
            f'<text x="64" fill="{colour(palette, i / ROWS * 0.8)}">{bar}</text><text x="294" text-anchor="end" class="ink">{counts[day]}</text></g></g>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace" font-size="14" font-weight="600" xml:space="preserve">
<title>{total} {unit} {source}, drawn as characters orbiting a black hole</title>
<style>.ink{{fill:#f4efe6}}.dim{{fill:#a39a8d}}.hot{{fill:{warm}}}.big{{font-size:52px;fill:#fff}}.in{{animation:in .7s cubic-bezier(.2,.7,.2,1) both}}@keyframes in{{from{{opacity:.35;transform:translateX(-8px)}}}}</style>
<defs><radialGradient id="g"><stop offset=".45" stop-color="{warm}" stop-opacity=".55"/><stop offset="1" stop-color="{warm}" stop-opacity="0"/></radialGradient></defs>
<rect width="{W}" height="{H}" rx="6" fill="#040304"/>
<g transform="translate({CX} {CY}) rotate({TILT})" text-anchor="middle">{"".join(lines)}<circle r="{90 if record and not moving else 62}" fill="url(#g)">{pulse}</circle><circle r="{CORE}" fill="#000" stroke="{rim}" stroke-width="1.5"/>
{chr(10).join(out)}
</g>
<text x="440" y="76" class="big">{total}</text><text x="{440 + 32 * len(str(total)) + 14}" y="58" class="ink">{unit}</text><text x="{440 + 32 * len(str(total)) + 14}" y="76" class="dim">{source}</text>
<text x="440" y="108" class="dim">{note}</text>
<text x="440" y="143" class="dim">Busiest days</text>
{chr(10).join(rows)}
<text x="440" y="292" class="{'hot' if record else 'dim'}">{news}</text>
</svg>
"""


def merge_prompts(stored, machine, usage):
    """Add one computer's daily prompt counts. Counts only grow, so late or repeated reports are harmless."""
    if not re.fullmatch(r"[0-9a-f]{6}", machine or ""):
        return stored
    days = stored.setdefault(machine, {})
    for day, count in re.findall(r"(20\d\d-[01]\d-[0-3]\d)=(\d{1,4})(?=,|$)", usage or ""):
        days[day] = max(days.get(day, 0), int(count))
    return stored


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def main():
    store, today = ROOT / "docs/contributions.json", dt.datetime.now(VIETNAM).date()
    if sys.argv[1] == "--data":
        data = json.loads(pathlib.Path(sys.argv[2]).read_text())
    else:
        old = json.loads(store.read_text()) if store.exists() else {}
        data = {"github": fetch_github(sys.argv[1])}
        try:
            data["claude"] = fetch_claude(sys.argv[1], today - dt.timedelta(days=365))
        except (urllib.error.URLError, KeyError, ValueError) as error:  # keep the last good numbers
            print(f"::warning::Claude commits not refreshed: {error}")
            data["claude"] = old.get("claude", {})
        data["prompts"] = merge_prompts(old.get("prompts", {}), os.environ.get("MACHINE"), os.environ.get("USAGE"))
    since, prompts = (today - dt.timedelta(days=365)).isoformat(), {}
    for days in data.setdefault("prompts", {}).values():
        for day, count in days.items():
            if since <= day <= today.isoformat() and count:
                prompts[day] = prompts.get(day, 0) + count
    github, commits = data["github"], data["claude"]
    claude_note = plural(len(prompts or commits), "active day") + (f", {plural(sum(commits.values()), 'commit')}" if prompts else "")
    systems = (
        ("contributions", github, GREEN, "contributions", "on GitHub, past year", plural(len(github), "active day")),
        ("claude-code", prompts or commits, AMBER, "prompts" if prompts else "commits", "with Claude Code", claude_note),
    )
    for name, counts, palette, unit, source, note in systems:
        for suffix, moving in (("", True), ("-still", False)):
            (ROOT / f"assets/{name}{suffix}.svg").write_text(draw(counts, palette, unit, source, note, today, moving), encoding="utf-8")
        print(f"{name}: {sum(counts.values())} {unit}. {headline(counts, today)[0]}")
    store.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
