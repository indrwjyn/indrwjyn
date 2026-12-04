#!/usr/bin/env python3
"""Generate a GitHub contribution streak card as a self-hosted SVG.

The script reads the contribution calendar from the GitHub GraphQL API and
renders three numbers: total contributions, current streak, and longest streak.
It only uses the Python standard library.

Environment variables:
    GH_TOKEN  Personal access token (needs read:user). Required.
    GH_USER   GitHub username. Defaults to GITHUB_REPOSITORY_OWNER.

Usage:
    python3 scripts/generate_streak.py assets/github-streak.svg
"""

import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape

API_URL = "https://api.github.com/graphql"

QUERY_CREATED = """
query($login: String!) {
  user(login: $login) { createdAt }
}
"""

QUERY_CALENDAR = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def graphql(query, variables, token):
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-streak-card",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise RuntimeError(f"GraphQL error: {body['errors']}")
    return body["data"]


def iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch_days(login, token):
    """Return (account creation date, {date: contribution count})."""
    created_raw = graphql(QUERY_CREATED, {"login": login}, token)["user"]["createdAt"]
    created = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)

    days = {}
    for year in range(created.year, now.year + 1):
        start = max(created, datetime(year, 1, 1, tzinfo=timezone.utc))
        end = min(datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc), now)
        data = graphql(
            QUERY_CALENDAR,
            {"login": login, "from": iso(start), "to": iso(end)},
            token,
        )
        calendar = data["user"]["contributionsCollection"]["contributionCalendar"]
        for week in calendar["weeks"]:
            for day in week["contributionDays"]:
                current = date.fromisoformat(day["date"])
                # Keep only days inside the requested range, because the first
                # and last weeks can be padded with days from neighbouring years.
                if start.date() <= current <= end.date():
                    days[current] = day["contributionCount"]
    return created.date(), days


def compute(days, limit):
    """Compute totals and streaks from a {date: count} mapping."""
    dates = sorted(d for d in days if d <= limit)
    if not dates:
        return {"total": 0, "current": None, "longest": None}

    total = sum(days[d] for d in dates)

    # Longest streak (ties go to the most recent one).
    best = None
    run_start = None
    run_len = 0
    previous = None
    for current in dates:
        if days[current] > 0:
            if previous is not None and (current - previous).days == 1 and days[previous] > 0:
                run_len += 1
            else:
                run_start, run_len = current, 1
            if best is None or run_len >= best[0]:
                best = (run_len, run_start, current)
        else:
            run_len = 0
        previous = current

    # Current streak, counted back from the latest day. If the latest day has
    # no contribution yet, the streak is still alive until the day ends.
    last = dates[-1]
    cursor = last if days[last] > 0 else last - timedelta(days=1)
    current_streak = None
    end_day = cursor
    length = 0
    while cursor in days and days[cursor] > 0:
        length += 1
        cursor -= timedelta(days=1)
    if length:
        current_streak = (length, cursor + timedelta(days=1), end_day)

    return {"total": total, "current": current_streak, "longest": best}


def fmt_day(day, with_year):
    text = f"{day.strftime('%b')} {day.day}"
    return f"{text}, {day.year}" if with_year else text


def fmt_range(start, end):
    if start == end:
        return fmt_day(start, False)
    return f"{fmt_day(start, start.year != end.year)} - {fmt_day(end, False)}"


def render(result, created):
    total = f"{result['total']:,}"
    since = f"{fmt_day(created, True)} - Present"

    current = result["current"]
    current_number = str(current[0]) if current else "0"
    current_range = fmt_range(current[1], current[2]) if current else "No active streak"

    longest = result["longest"]
    longest_number = f"{longest[0]:,}" if longest else "0"
    longest_range = fmt_range(longest[1], longest[2]) if longest else "No streak yet"

    font = "'JetBrains Mono', 'SF Mono', Consolas, 'Courier New', monospace"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="560" height="200" viewBox="0 0 560 200" role="img" aria-labelledby="title desc">
  <title id="title">GitHub contribution streak</title>
  <desc id="desc">{escape(total)} total contributions, current streak {escape(current_number)} days, longest streak {escape(longest_number)} days.</desc>
  <rect x="0.5" y="0.5" width="559" height="199" rx="8" fill="#070b14" stroke="#1e293b"/>

  <g fill="none" stroke="#22d3ee" stroke-width="2" stroke-opacity="0.8">
    <path d="M12 28V12H28"/>
    <path d="M532 12H548V28"/>
    <path d="M12 172V188H28"/>
    <path d="M532 188H548V172"/>
  </g>

  <g stroke="#1e293b" stroke-width="1.5">
    <line x1="187" y1="42" x2="187" y2="158"/>
    <line x1="373" y1="42" x2="373" y2="158"/>
  </g>

  <g font-family="{font}" text-anchor="middle">
    <text x="93.5" y="98" font-size="30" font-weight="700" fill="#e6edf7">{escape(total)}</text>
    <text x="93.5" y="124" font-size="12" fill="#94a3b8" letter-spacing="0.5">Total Contributions</text>
    <text x="93.5" y="146" font-size="10" fill="#64748b">{escape(since)}</text>

    <circle cx="280" cy="80" r="44" fill="none" stroke="#22d3ee" stroke-width="6"/>
    <circle cx="280" cy="36" r="13" fill="#070b14"/>
    <path transform="translate(280 36)" fill="#22d3ee" d="M0,-12 C3,-6 9,-3 9,3 C9,8 5,12 0,12 C-5,12 -9,8 -9,3 C-9,-1 -6,-4 -4,-7 C-3,-4 -2,-3 0,-3 C1,-6 1,-9 0,-12 Z"/>
    <text x="280" y="92" font-size="34" font-weight="700" fill="#e6edf7">{escape(current_number)}</text>
    <text x="280" y="152" font-size="13" font-weight="700" fill="#e6edf7" letter-spacing="0.5">Current Streak</text>
    <text x="280" y="172" font-size="10" fill="#64748b">{escape(current_range)}</text>

    <text x="466.5" y="98" font-size="30" font-weight="700" fill="#e6edf7">{escape(longest_number)}</text>
    <text x="466.5" y="124" font-size="12" fill="#94a3b8" letter-spacing="0.5">Longest Streak</text>
    <text x="466.5" y="146" font-size="10" fill="#64748b">{escape(longest_range)}</text>
  </g>
</svg>
"""


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: generate_streak.py OUTPUT.svg")

    token = os.environ.get("GH_TOKEN")
    login = os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER")
    if not token or not login:
        sys.exit("GH_TOKEN and GH_USER (or GITHUB_REPOSITORY_OWNER) must be set.")

    created, days = fetch_days(login, token)
    # Allow one day ahead of UTC so users east of UTC still see "today".
    limit = datetime.now(timezone.utc).date() + timedelta(days=1)
    result = compute(days, limit)
    svg = render(result, created)

    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
    with open(sys.argv[1], "w", encoding="utf-8") as handle:
        handle.write(svg)
    print(f"Wrote {sys.argv[1]}: total={result['total']}, "
          f"current={result['current']}, longest={result['longest']}")


if __name__ == "__main__":
    main()
