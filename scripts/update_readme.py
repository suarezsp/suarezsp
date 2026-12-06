#!/usr/bin/env python3
"""Refresh the Activity block in README.md with the last commit date of each project.

Reads public data only (GitHub REST API). Writes only between the markers
<!-- ACTIVITY:START --> and <!-- ACTIVITY:END -->. Commit messages are never copied.
Run by .github/workflows/update-readme.yml, or locally: python3 scripts/update_readme.py
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
REPOS = [
    ("Atlas", "Morse-Technologies/atlas"),
    ("Viper", "Morse-Technologies/viper"),
    ("clean-n-code", "suarezsp/clean-n-code"),
    ("devwidgets", "suarezsp/dev-widgets"),
]
START, END = "<!-- ACTIVITY:START -->", "<!-- ACTIVITY:END -->"


def get(url: str):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "suarezsp-profile-readme"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def last_commit_date(full_name: str) -> str:
    data = get(f"https://api.github.com/repos/{full_name}/commits?per_page=1")
    iso = data[0]["commit"]["committer"]["date"]
    return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").strftime("%-d %b %Y")


def main() -> int:
    lines = []
    for label, full in REPOS:
        try:
            when = last_commit_date(full)
        except Exception as exc:  # keep the previous block when the API fails
            print(f"skip: {full}: {exc}", file=sys.stderr)
            return 0
        lines.append(f'<a href="https://github.com/{full}">{label}</a>, last commit {when}')
    block = '<p align="center">\n  ' + "<br/>\n  ".join(lines) + "\n</p>"
    text = README.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    new = f"{START}\n{block}\n{END}"
    if not pattern.search(text):
        print("markers not found", file=sys.stderr)
        return 1
    updated = pattern.sub(lambda _: new, text)
    if updated != text:
        README.write_text(updated, encoding="utf-8")
        print("README.md updated")
    else:
        print("no change")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
