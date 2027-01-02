"""Summarize explicit public opt-ins. Never print or persist accounts or comments."""

import json
import os
import re
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

THREADS = {"CodeTrials": 51, "CodeAtlas": 52, "MyFinance": 76}
SIGNAL = re.compile(r"trial-v1 (example|own) (changed|same|unsure|blocked)")


def summarize(comments):
    dates = {}
    own, changed, blocked, finished = set(), set(), set(), set()
    for row in comments:
        user = row.get("user") or {}
        uid = user.get("id")
        if not uid or user.get("type") != "User" or not user.get("login"):
            continue
        if user["login"].casefold() == "aryansaini26" or row.get("author_association") in {
            "OWNER",
            "MEMBER",
            "COLLABORATOR",
            "CONTRIBUTOR",
        }:
            continue
        marker = SIGNAL.fullmatch((row.get("body") or "").partition("\n")[0].strip())
        if not marker:
            continue
        context, result = marker.groups()
        if result == "blocked":
            blocked.add(uid)
            continue
        day = datetime.fromisoformat(row["created_at"]).astimezone(UTC).date()
        dates.setdefault(uid, set()).add(day)
        finished.add(uid)
        if context == "own":
            own.add(uid)
            if result == "changed":
                changed.add(uid)
    return [
        len(finished),
        sum(len(days) >= 2 for days in dates.values()),
        len(own),
        len(changed),
        len(blocked - finished),
    ]


def comments(repo, issue, read=urllib.request.urlopen):
    for page in range(1, 11):
        url = f"https://api.github.com/repos/AryanSaini26/{repo}/issues/{issue}/comments"
        request = urllib.request.Request(
            f"{url}?per_page=100&page={page}", headers={"User-Agent": "pilot-aggregate"}
        )
        with read(request, timeout=15) as response:
            rows = json.load(response)
        if not isinstance(rows, list):
            raise ValueError("Unexpected response")
        yield from rows
        if len(rows) < 100:
            return
    raise RuntimeError("Page limit reached. Do not report partial results.")


def report():
    lines = [
        "### Voluntary GitHub reports by account",
        "",
        "| Project | Completed | Repeat accounts | Own task | Own decision changed | Blocked only |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for repo, number in THREADS.items():
        values = summarize(comments(repo, number))
        label = "Stratum" if repo == "CodeAtlas" else repo
        link = f"https://github.com/AryanSaini26/{repo}/issues/{number}"
        lines.append(f"| [{label}]({link}) | " + " | ".join(map(str, values)) + " |")
    lines += [
        "",
        "Only explicit trial-v1 responses count. Completed includes examples.",
        "Repeat means completed reports on separate dates. Columns overlap.",
        "These are self-reports, with no independent verification of use or identity.",
        "A zero means no qualifying public reports.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    summary = report()
    print(summary)
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as f:
            f.write(summary)
