#!/usr/bin/env python3
"""Refresh the numbers in population.svg with live GitHub data."""

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone

USERNAME = "prajwal896"
SVG_PATH = "population.svg"
REST_URL = "https://api.github.com"
GRAPHQL_URL = "https://api.github.com/graphql"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

REQUIRED_LABELS = ("STARS", "CONTRIBUTIONS", "REPOS", "FOLLOWERS")
OPTIONAL_LABELS = ("FOLLOWING",)


def request_json(url, payload=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_total_stars():
    total = 0
    page = 1
    while True:
        repos = request_json(
            f"{REST_URL}/users/{USERNAME}/repos?per_page=100&type=owner&page={page}"
        )
        total += sum(repo["stargazers_count"] for repo in repos if not repo["private"])
        if len(repos) < 100:
            return total
        page += 1


def graphql(query, variables):
    result = request_json(GRAPHQL_URL, {"query": query, "variables": variables})
    if result.get("errors"):
        raise RuntimeError(f"GraphQL errors: {result['errors']}")
    return result["data"]


def fetch_total_contributions(created_at):
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    now = datetime.now(timezone.utc)
    first_year = int(created_at[:4])
    total = 0
    for year in range(first_year, now.year + 1):
        end = (
            now.strftime("%Y-%m-%dT%H:%M:%SZ")
            if year == now.year
            else f"{year}-12-31T23:59:59Z"
        )
        data = graphql(
            query,
            {"login": USERNAME, "from": f"{year}-01-01T00:00:00Z", "to": end},
        )
        collection = data["user"]["contributionsCollection"]
        total += collection["contributionCalendar"]["totalContributions"]
    return total


def find_number(svg, label):
    """Return the regex match for the number that follows a label, or None
    if the label does not exist. Raise if the layout is not as expected."""
    # Blank out comments without shifting character positions.
    searchable = re.sub(
        r"<!--.*?-->",
        lambda m: " " * len(m.group(0)),
        svg,
        flags=re.DOTALL,
    )
    labels = list(re.finditer(rf">\s*{label}\s*</(?:text|tspan)\s*>", searchable))
    if not labels:
        return None
    if len(labels) > 1:
        raise RuntimeError(f"Label {label} appears more than once in {SVG_PATH}")
    text_node = re.compile(r">([^<>]*[^<>\s][^<>]*)<")
    node = text_node.search(searchable, labels[0].end() - 1)
    if node:
        number = re.compile(r"\s*(\d[\d,]*)\s*").fullmatch(
            searchable, node.start(1), node.end(1)
        )
        if number:
            return number
    raise RuntimeError(f"No number found directly after label {label} in {SVG_PATH}")


def update_svg(values):
    with open(SVG_PATH, "rb") as file:
        original = file.read()
    svg = original.decode("utf-8")
    for label in REQUIRED_LABELS + OPTIONAL_LABELS:
        match = find_number(svg, label)
        if match is None:
            if label in REQUIRED_LABELS:
                raise RuntimeError(f"Required label {label} not found in {SVG_PATH}")
            continue
        old = match.group(1)
        value = values[label]
        if value is None:
            if int(old.replace(",", "")) == 0:
                raise RuntimeError(f"No value for {label} and existing value is 0")
            print(f"::warning::Keeping existing {label} value: {old}")
            continue
        new = f"{value:,}" if "," in old else str(value)
        svg = svg[: match.start(1)] + new + svg[match.end(1) :]
    updated = svg.encode("utf-8")
    if updated == original:
        print(f"{SVG_PATH} is already up to date")
        return
    with open(SVG_PATH, "wb") as file:
        file.write(updated)
    print(f"Updated {SVG_PATH}")


def main():
    user = request_json(f"{REST_URL}/users/{USERNAME}")
    contributions = None
    if TOKEN:
        try:
            contributions = fetch_total_contributions(user["created_at"])
            if contributions == 0:
                print("::warning::GraphQL returned 0 contributions, ignoring it")
                contributions = None
        except (
            urllib.error.URLError,
            TimeoutError,
            RuntimeError,
            KeyError,
            TypeError,
            ValueError,
        ) as error:
            print(f"::warning::Could not fetch contributions: {error}")
    else:
        print("::warning::GITHUB_TOKEN is not set, cannot fetch contributions")
    values = {
        "STARS": fetch_total_stars(),
        "CONTRIBUTIONS": contributions,
        "REPOS": user["public_repos"],
        "FOLLOWERS": user["followers"],
        "FOLLOWING": user["following"],
    }
    for label, value in values.items():
        print(f"{label}: {value if value is not None else 'unavailable'}")
    update_svg(values)


if __name__ == "__main__":
    main()
