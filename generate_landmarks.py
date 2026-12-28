#!/usr/bin/env python3
"""Refresh the card footers in landmarks.svg with live GitHub data."""

import json
import os
import re
import urllib.request
from datetime import datetime

USERNAME = "prajwal896"
SVG_PATH = "landmarks.svg"
REST_URL = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

# Same order as the cards in landmarks.svg.
REPOS = (
    "signspeak",
    "insights-ai-data-axel-hackathon",
    "safety-walk-app",
    "flybase-hackathon",
)

STAR = r"(?:★|&#9733;|&#[xX]2605;|&starf;|&bigstar;)"
DOT = r"(?:·|&#183;|&#[xX](?:00)?[bB]7;|&middot;|&centerdot;)"

FOOTER = re.compile(
    rf"(?P<prefix>{STAR}\s*)"
    r"(?P<stars>\d[\d,]*)"
    rf"(?P<middle>\s*{DOT}\s*updated\s+)"
    r"(?P<date>recently|[A-Z][a-z]{2} \d{1,2}, \d{4})"
)


def fetch_repo(slug):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request(
        f"{REST_URL}/repos/{USERNAME}/{slug}", headers=headers
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        repo = json.load(response)
    pushed = datetime.strptime(repo["pushed_at"], "%Y-%m-%dT%H:%M:%SZ")
    date = f"{pushed:%b} {pushed.day}, {pushed.year}"
    return repo["stargazers_count"], date


def main():
    with open(SVG_PATH, "rb") as file:
        original = file.read()
    svg = original.decode("utf-8")
    count = len(FOOTER.findall(svg))
    if count != len(REPOS):
        raise RuntimeError(
            f"Expected {len(REPOS)} footers in {SVG_PATH}, found {count}"
        )
    results = []
    for slug in REPOS:
        stars, date = fetch_repo(slug)
        print(f"{slug}: {stars} stars, updated {date}")
        results.append((stars, date))
    values = iter(results)

    def replace(match):
        stars, date = next(values)
        return f"{match['prefix']}{stars}{match['middle']}{date}"

    updated = FOOTER.sub(replace, svg).encode("utf-8")
    if updated == original:
        print(f"{SVG_PATH} is already up to date")
        return
    with open(SVG_PATH, "wb") as file:
        file.write(updated)
    print(f"Updated {SVG_PATH}")


if __name__ == "__main__":
    main()
