#!/usr/bin/env python3
"""Build README.md and LinkedIn copy text from data/profile.toml.

Usage:
    python scripts/build_readme.py
    python scripts/build_readme.py --readme OUT.md --linkedin OUT.md

Requires Python 3.11 or newer (tomllib is part of the standard library).
"""

import argparse
import sys
from html import escape
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    sys.exit("Python 3.11 or newer is required (tomllib is missing).")

ROOT = Path(__file__).resolve().parent.parent
ACCENT = "22d3ee"
BADGE_BG = "0b1220"


def badge(label, logo=None):
    name = label.replace(" ", "_").replace("-", "--")
    url = f"https://img.shields.io/badge/{name}-{BADGE_BG}?style=flat-square"
    if logo:
        url += f"&logo={logo}&logoColor={ACCENT}"
    return f"![{label}]({url})"


def link_badge(label, url, logo=None):
    src = f"https://img.shields.io/badge/{label}-{BADGE_BG}?style=flat-square"
    src += f"&logo={logo}&logoColor={ACCENT}" if logo else f"&logoColor={ACCENT}"
    return f'  <a href="{url}"><img src="{src}" alt="{label}"></a>'


def build_readme(data):
    ident = data["identity"]
    user = ident["github"]

    about_lines = "\n".join(
        f"{key + ':':<12}{value}" for key, value in data["about"].items()
    )

    stack_rows = "\n".join(
        f"| `{group['domain']}` | "
        + " ".join(badge(i["label"], i.get("logo")) for i in group["items"])
        + " |"
        for group in data["stack"]
    )

    groups = {}
    for p in data["projects"]:
        groups.setdefault(p.get("domain") or p["track"], []).append(p)

    project_rows = ["<table>", "  <tr><th>Domain</th><th>Project</th><th>Summary</th></tr>"]
    for domain, items in groups.items():
        for index, p in enumerate(items):
            if p.get("private"):
                name = f"{escape(p['repo'])} (private)"
            else:
                name = f'<a href="https://github.com/{user}/{p["repo"]}">{escape(p["repo"])}</a>'
            summary = escape(p["summary"])
            if p.get("demo"):
                summary += f' (<a href="{p["demo"]}">live demo</a>)'
            first = ""
            if index == 0:
                first = f'<td rowspan="{len(items)}" valign="top"><code>{escape(domain)}</code></td>'
            project_rows.append(f"  <tr>{first}<td>{name}</td><td>{summary}</td></tr>")
    project_rows.append("</table>")
    project_rows = "\n".join(project_rows)

    credentials = "\n".join(f"- {c['text']}" for c in data["credentials"])

    top_links = "\n".join(
        [
            link_badge("LinkedIn", ident["linkedin"]),
            link_badge("Instagram", ident["instagram"], "instagram"),
            link_badge("GitHub", f"https://github.com/{user}", "github"),
        ]
    )

    return f'''<p align="center">
  <img src="./assets/profile-banner.svg" alt="{ident['name']}, Informatics Engineering Student" width="100%">
</p>

<p align="center">
{top_links}
</p>

<img src="./assets/section-about.svg" alt="About" width="100%">

```yaml
{about_lines}
```

<img src="./assets/section-stack.svg" alt="Stack" width="100%">

| Domain | Stack |
| --- | --- |
{stack_rows}

<img src="./assets/section-projects.svg" alt="Projects" width="100%">

{project_rows}

<img src="./assets/section-credentials.svg" alt="Credentials" width="100%">

{credentials}

<img src="./assets/section-statistics.svg" alt="Statistics" width="100%">

<table>
  <tr>
    <td width="55%" valign="middle">
      <img src="./assets/github-streak.svg" alt="GitHub contribution streak" width="100%">
    </td>
    <td width="45%" valign="middle">
      <img src="./metrics.plugin.languages.svg" alt="Most used languages" width="100%">
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/{user}/{user}/output/galaga-contribution-graph-dark.svg" alt="Galaga contribution graph" width="100%">
</p>
'''


def build_linkedin(data):
    li = data["linkedin"]
    out = ["# LinkedIn copy sheet", "", "## Headline", "", li["headline"], "",
           "## About", "", li["about"].strip(), "", "## Skills (safe to add)", ""]
    out += [f"- {s}" for s in li["skills"]]
    if li.get("pending_skills"):
        out += ["", "## Skills to add only after there is a project as proof", ""]
        out += [f"- {s}" for s in li["pending_skills"]]

    out += ["", "## Licenses and certifications", ""]
    for c in li.get("certifications", []):
        issued = c.get("issued") or "date not filled in yet"
        out.append(f"- {c['name']} | {c['issuer']} | {issued}")

    out += ["", "## Experience", ""]
    for e in li.get("experience", []):
        out.append(f"- {e['role']} | {e['organization']} | {e['start']} to {e['end']}")

    ident = data["identity"]
    out += ["", "## Education", "",
            f"- Bachelor's degree, Informatics | {ident['university']} | "
            f"{ident['study_start']} to {ident['study_end']}"]

    out += ["", "## GitHub repository About", ""]
    for g in data.get("github_about", []):
        out += [f"### {g['repo']}", "", g["description"], "",
                "Topics: " + ", ".join(g["topics"]), ""]

    gaps = data.get("todo", {}).get("evidence_gaps", [])
    if gaps:
        out += ["## Open evidence gaps", ""] + [f"- {g}" for g in gaps]
    return "\n".join(out).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(ROOT / "data" / "profile.toml"))
    parser.add_argument("--readme", default=str(ROOT / "README.md"))
    parser.add_argument("--linkedin", default=str(ROOT / ".local" / "linkedin.md"))
    args = parser.parse_args()

    with open(args.data, "rb") as handle:
        data = tomllib.load(handle)

    Path(args.readme).write_text(build_readme(data), encoding="utf-8", newline="\n")
    linkedin_path = Path(args.linkedin)
    linkedin_path.parent.mkdir(parents=True, exist_ok=True)
    linkedin_path.write_text(build_linkedin(data), encoding="utf-8", newline="\n")
    print(f"README  -> {args.readme}")
    print(f"LinkedIn -> {args.linkedin}")


if __name__ == "__main__":
    main()
