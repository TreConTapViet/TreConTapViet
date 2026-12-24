"""Draw two contribution calendars for the profile: GitHub activity (green) and work with Claude Code (orange).

One square = one day, brighter = busier. Claude Code activity is the number of commits with a "Co-Authored-By: Claude"
line plus the prompts, and the commits in private repositories, reported by tools/claude-activity.mjs.
A day that beats every earlier day is announced as a new record for a week.
  In the workflow:  GITHUB_TOKEN=... python contributions.py <login>
  Offline preview:  python contributions.py --data data.json   ({"github": {"2026-12-01": 3}, "claude": {...}, "prompts": {"machine": {...}}})
"""
import datetime as dt
import json
import math
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
RECORD_DAYS = 7
VIETNAM = dt.timezone(dt.timedelta(hours=7))
WEEKS, CELL, STEP, LEFT, TOP, W, H = 53, 10, 13, 50, 72, 760, 204
SWEEP = 7  # seconds for one pass of light across the year
GREEN = ("#161b22", "#0e4429", "#006d32", "#26a641", "#39d353")
ORANGE = ("#161b22", "#4a2413", "#8a4120", "#cf6a35", "#ff9a5c")
NAMES = {"Trần Nhật Minh", "nhatzmynh"}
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


def pages(url):
    for page in range(1, 11):
        try:
            batch = call(f"{url}&per_page=100&page={page}")
        except urllib.error.HTTPError as error:
            if error.code == 409:  # the repository is still empty
                return
            raise
        yield from batch
        if len(batch) < 100:
            return


def fetch_claude(login, since):
    """Count the owner's commits co-authored with Claude, on every branch of their public repositories.

    Some commits were made with an unlinked computer e-mail, so the author name counts too. A commit that was
    rebased or cherry-picked onto another branch keeps its date and title, and is counted once.
    """
    seen, counts = set(), {}
    for repo in pages(f"users/{login}/repos?type=owner"):
        if repo["fork"]:
            continue
        for branch in pages(f"repos/{repo['full_name']}/branches?"):
            for c in pages(f"repos/{repo['full_name']}/commits?sha={branch['commit']['sha']}&since={since}T00:00:00Z"):
                author, message = c["commit"]["author"], c["commit"]["message"]
                key = author["date"], message.split("\n")[0]
                mine = (c["author"] or {}).get("login") == login or author["name"] in NAMES
                if not mine or key in seen or not CLAUDE.search(message):
                    continue
                seen.add(key)
                day = dt.datetime.fromisoformat(author["date"].replace("Z", "+00:00")).astimezone(VIETNAM).date().isoformat()
                counts[day] = counts.get(day, 0) + 1
    return counts


def headline(counts, today):
    """Return (text, is_new_record) for the line under the list."""
    if not counts:
        return "", False
    best = max(counts, key=lambda d: (counts[d], -dt.date.fromisoformat(d).toordinal()))  # first day to reach the top
    before = max((n for d, n in counts.items() if d < best), default=0)
    if before and (today - dt.date.fromisoformat(best)).days < RECORD_DAYS:
        return f"New record: {counts[best]} on {label(best)}, was {before}", True
    day, streak = today if today.isoformat() in counts else today - dt.timedelta(days=1), 0
    while day.isoformat() in counts:
        streak, day = streak + 1, day - dt.timedelta(days=1)
    if streak >= 3:
        return f"{streak}-day streak. Record: {counts[best]} in a day", False
    return f"Record to beat: {counts[best]} on {label(best)}", False


def label(day):
    d = dt.date.fromisoformat(day)
    return f"{d:%b} {d.day}"


def scale(counts):
    """The count that gets the brightest colour. One exceptional day must not turn all the others dark, so outliers are left out."""
    values = sorted(counts.values()) or [1]
    low, high = values[len(values) // 4], values[3 * len(values) // 4]
    return max(n for n in values if n <= high + 1.5 * (high - low))


def draw(counts, palette, title, note, today, moving):
    """One calendar as SVG. The grey light that passes over it is a CSS animation, so it needs no script."""
    news, record = headline(counts, today)
    top, full, bright = max(counts.values(), default=1), scale(counts), palette[4]
    first = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 7 * (WEEKS - 1))  # a Sunday, like on GitHub
    cells, months, month = [], [], None
    for index in range((today - first).days + 1):
        day = first + dt.timedelta(days=index)
        week, row = divmod(index, 7)
        x, y, n = LEFT + week * STEP, TOP + row * STEP, counts.get(day.isoformat(), 0)
        if row == 0 and day.month != month:
            month = day.month
            months.append((week, f"{day:%b}"))
        level = min(4, math.ceil(4 * math.sqrt(n / full))) if n else 0
        kind = "d" if n else ""
        if record and n == top:
            kind += " best"
        if day == today and moving:
            cells.append(f'<rect class="now" x="{x - 1.5}" y="{y - 1.5}" width="{CELL + 3}" height="{CELL + 3}" rx="3" fill="none" stroke="{bright}"/>')
        style = f' class="{kind}" style="animation-delay:{(x / W * 0.5) * SWEEP:.2f}s"' if n and moving else ""
        cells.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{palette[level]}"{style}/>')
    if len(months) > 1 and months[1][0] - months[0][0] < 3:  # no room for a month that is only a week or two wide
        months.pop(0)
    if months and months[-1][0] > WEEKS - 2:
        months.pop()
    names = "".join(f'<text x="{LEFT + w * STEP}" y="62">{m}</text>' for w, m in months)
    names += "".join(f'<text x="18" y="{TOP + r * STEP + 9}">{d}</text>' for r, d in ((1, "Mon"), (3, "Wed"), (5, "Fri")))
    legend = "".join(f'<rect x="{642 + i * STEP}" y="177" width="{CELL}" height="{CELL}" rx="2" fill="{c}"/>' for i, c in enumerate(palette))
    motion = f"""
.d{{transform-box:fill-box;transform-origin:center;animation:pop {SWEEP}s ease-in-out infinite}}
.best{{filter:drop-shadow(0 0 3px {bright})}}
#light{{animation:sweep {SWEEP}s linear infinite}}
.now{{animation:now 2.4s ease-in-out infinite}}
@keyframes now{{50%{{opacity:.15}}}}
@keyframes pop{{0%,9%,100%{{transform:scale(1)}}4%{{transform:scale(1.5);filter:brightness(1.35) drop-shadow(0 0 4px {bright})}}}}
@keyframes sweep{{0%{{transform:translateX(-60px) skewX(-18deg)}}50%,100%{{transform:translateX({W + 60}px) skewX(-18deg)}}}}
@media(prefers-reduced-motion:reduce){{.d,.now,#light{{animation:none}}}}""" if moving else ""
    light = f"""<defs><linearGradient id="g"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/>\
<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>\
<pattern id="p" x="{LEFT}" y="{TOP}" width="{STEP}" height="{STEP}" patternUnits="userSpaceOnUse"><rect width="{CELL}" height="{CELL}" rx="2" fill="#fff"/></pattern>\
<mask id="m"><rect x="{LEFT}" y="{TOP}" width="{WEEKS * STEP}" height="{7 * STEP}" fill="url(#p)"/></mask></defs>
<g mask="url(#m)"><rect id="light" x="-120" y="{TOP}" width="120" height="{7 * STEP}" fill="url(#g)"/></g>""" if moving else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{title}. {note}. {news}">
<style>text{{font:11px -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;fill:#8b949e}}
.title{{font-size:16px;font-weight:600;fill:#f0f6fc}}.hot{{fill:{bright}}}.end{{text-anchor:end}}{motion}</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="8" fill="#0d1117" stroke="#30363d"/>
<text x="18" y="32" class="title">{title}</text><text x="{W - 18}" y="32" class="end{' hot' if record else ''}">{news}</text>
{names}
{''.join(cells)}
{light}
<text x="{LEFT}" y="186">{note}</text><text x="634" y="186" class="end">Less</text>{legend}<text x="{642 + 5 * STEP + 5}" y="186">More</text>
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


def replace_commits(stored, machine, commits):
    """Keep one computer's latest count of commits in private repositories, which the workflow token cannot read.

    Each report covers the whole year, so it replaces the last one: a repository that becomes public is not counted twice.
    """
    if commits and re.fullmatch(r"[0-9a-f]{6}", machine or ""):
        stored[machine] = {day: int(n) for day, n in re.findall(r"(20\d\d-[01]\d-[0-3]\d)=(\d{1,4})(?=,|$)", commits)}
    return stored


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def recent(counts, today):
    since = (today - dt.timedelta(days=29)).isoformat()
    return f"{sum(n for day, n in counts.items() if day >= since)} in the last 30 days"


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
        data["private"] = replace_commits(old.get("private", {}), os.environ.get("MACHINE"), os.environ.get("COMMITS"))
    since, prompts = (today - dt.timedelta(days=365)).isoformat(), {}
    for days in data.setdefault("prompts", {}).values():
        for day, count in days.items():
            if since <= day <= today.isoformat() and count:
                prompts[day] = prompts.get(day, 0) + count
    github, commits, private = data["github"], dict(data["claude"]), {}
    for days in data.setdefault("private", {}).values():  # computers see the same repositories: take the highest, do not add up
        for day, count in days.items():
            if since <= day <= today.isoformat():
                private[day] = max(private.get(day, 0), count)
    for day, count in private.items():
        commits[day] = commits.get(day, 0) + count
    claude = {day: commits.get(day, 0) + prompts.get(day, 0) for day in {*commits, *prompts}}
    split = plural(sum(commits.values()), "commit") + (f" and {plural(sum(prompts.values()), 'prompt')}" if prompts else "")
    calendars = (
        ("calendar-github", github, GREEN, f"{plural(sum(github.values()), 'contribution')} on GitHub in the last year", f"{plural(len(github), 'active day')}, {recent(github, today)}"),
        ("calendar-claude", claude, ORANGE, f"{plural(sum(claude.values()), 'contribution')} with Claude Code in the last year", f"{split}, {recent(claude, today)}"),
    )
    for name, counts, palette, title, note in calendars:
        for suffix, moving in (("", True), ("-still", False)):
            (ROOT / f"assets/{name}{suffix}.svg").write_text(draw(counts, palette, title, note, today, moving), encoding="utf-8")
        print(f"{title}. {note}. {headline(counts, today)[0]}")
    store.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
