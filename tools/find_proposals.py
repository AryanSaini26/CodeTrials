"""Find earlier proposals and turn a reviewer-selected pair into a comparison input.

Read only. CLI output or a local snapshot is data. No checkouts, comments or
execution of PR contents. Review links are evidence to inspect, never decisions.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

FIELDS = "number,title,state,url,headRefOid,author,files,body,comments,reviews,createdAt,closedAt"
LIMIT = 50
MAX_BYTES = 16 * 1024 * 1024


def read(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.snapshot:
        with args.snapshot.open("rb") as file:
            raw = file.read(MAX_BYTES + 1)
    else:
        # Arguments are never evaluated as shell or as a gh template.
        result = subprocess.run(
            [
                "gh",
                "pr",
                "list",
                "--repo",
                f"github.com/{args.repo}",
                "--state",
                "all",
                "--limit",
                str(LIMIT),
                "--search",
                args.search,
                "--json",
                FIELDS,
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=True,
            timeout=45,
        )
        raw = result.stdout
    if len(raw) > MAX_BYTES:
        raise ValueError("Use a smaller search or a snapshot up to 16 MiB")
    data = json.loads(raw)
    if not isinstance(data, list) or len(data) > 500 or not all(isinstance(v, dict) for v in data):
        raise ValueError("Expected an array of up to 500 GitHub pull requests")
    return data


def text(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("Expected GitHub text fields")
    return " ".join(value.split())


def collect(
    rows: list[dict[str, Any]], repo: str, issue: int | None, term: str, path: str
) -> list[dict[str, Any]]:
    seen: set[int] = set()
    hits: list[dict[str, Any]] = []
    origin = f"https://github.com/{repo}"
    # "refs #12" is different from "fixes #12". A matching phrase is only a lead.
    fix = (
        re.compile(
            r"\b(?:fix(?:es|ed)?|close[sd]?|resolv(?:e|es|ed))\s*:?\s*(?:"
            + re.escape(origin)
            + r"/issues/|(?:"
            + re.escape(repo)
            + r")?#)"
            + str(issue)
            + r"(?!\d)",
            re.I,
        )
        if issue
        else None
    )
    for row in rows:
        n = row["number"]
        if type(n) is not int or n < 1 or n in seen:
            raise ValueError("Invalid or repeated PR number")
        seen.add(n)
        url = f"{origin}/pull/{n}"
        if not isinstance(row["url"], str) or row["url"].casefold() != url.casefold():
            raise ValueError("Snapshot URL does not match repository and PR number")
        if not re.fullmatch("[0-9a-f]{40}", row["headRefOid"]):
            raise ValueError("Missing exact head revision")
        state = row["state"]
        if state not in ("OPEN", "MERGED", "CLOSED"):
            raise ValueError("Unknown pull request state")
        title = text(row["title"])
        body = row.get("body") or ""
        if not isinstance(body, str):
            raise ValueError("Invalid pull request body")
        reasons = []
        if fix and fix.search(body):
            reasons.append("closing phrase")
        if term and term.casefold() in (title + " " + body).casefold():
            reasons.append("term")
        if path and path in {f["path"] for f in row.get("files", [])}:
            reasons.append("file")
        context = []
        for note in (row.get("comments") or []) + (row.get("reviews") or []):
            href = note.get("url") or ""
            parts = urlsplit(href)
            if (
                parts.scheme == "https"
                and parts.netloc == "github.com"
                and not parts.query
                and parts.path.casefold() == f"/{repo}/pull/{n}".casefold()
                and re.fullmatch(r"(?:issuecomment-|pullrequestreview-)[0-9]+", parts.fragment)
            ):
                context.append(
                    {
                        "url": url + "#" + parts.fragment,
                        "by": text((note.get("author") or {}).get("login", "unknown")),
                    }
                )
        hits.append(
            {
                "number": n,
                "state": state,
                "title": title,
                "url": url,
                "author": text((row.get("author") or {}).get("login", "unknown")),
                "revision": row["headRefOid"],
                "matches": reasons,
                "review_links": context,
                "created": row["createdAt"],
                "closed": row.get("closedAt"),
            }
        )

    def ranking(entry: dict[str, Any]) -> tuple[bool, bool, bool, int]:
        why = entry["matches"]
        return ("closing phrase" not in why, "term" not in why, "file" not in why, entry["number"])

    return sorted(hits, key=ranking)


def proposal(hit: dict[str, Any]) -> dict[str, str]:
    return {
        "label": "#" + str(hit["number"]),
        "author": hit["author"],
        "revision": hit["revision"],
        "source": hit["url"],
        "contribution": hit["title"],
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="GitHub owner/name")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--snapshot", type=Path, help="Local gh pr list --json export")
    mode.add_argument("--search", help="Read up to 50 open, closed and merged PRs via gh")
    parser.add_argument("--issue", type=int)
    parser.add_argument("--term", default="")
    parser.add_argument("--path", default="")
    parser.add_argument("--pair", nargs=2, type=int, metavar=("LEFT", "RIGHT"))
    parser.add_argument("--version", help="Contract version, required with --pair")
    parser.add_argument("--input", type=Path, help="JSON input object, required with --pair")
    opts = parser.parse_args(argv)
    if not re.fullmatch(r"[\w][\w.-]*/[\w.][\w.-]*", opts.repo, re.ASCII) or (
        opts.repo.split("/")[1] in (".", "..")
    ):
        parser.error("Use a GitHub owner and repository")
    if opts.issue is not None and opts.issue <= 0:
        parser.error("Issue numbers must be positive")
    if opts.search is not None and (not opts.search.strip() or opts.search.startswith("-")):
        parser.error("Enter a GitHub search term")
    if (opts.pair or opts.input or opts.version is not None) and not (
        opts.pair
        and opts.pair[0] != opts.pair[1]
        and opts.version
        and opts.version.strip()
        and opts.input
    ):
        parser.error("Use --pair with two distinct numbers, --version and --input")
    try:
        hits = collect(read(opts), opts.repo, opts.issue, opts.term, opts.path)
        if not opts.pair:
            print(
                json.dumps(
                    {
                        "repository": opts.repo,
                        "candidates": hits,
                        "limit": None if opts.snapshot else LIMIT,
                        "notice": "Check the linked discussions. These are leads, not rulings.",
                    },
                    indent=2,
                )
            )
            return
        from codetrials.fixes.review import Comparison
        from codetrials.rollback.protocol import parse
        from codetrials.rollback.protocol import read as read_case

        indexed = {item["number"]: item for item in hits}
        a, b = opts.pair
        if a not in indexed or b not in indexed:
            parser.error("Select two proposals present in the search result")
        record = Comparison.model_validate(
            {
                "format": "codetrials.compare.v1",
                "title": f"Compare #{a} and #{b}",
                "scope": opts.repo,
                "version": opts.version,
                "as_of": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "basis": "source",
                "left": proposal(indexed[a]),
                "right": proposal(indexed[b]),
                "cases": [
                    {
                        "id": "first",
                        "title": "Contributor input",
                        "input": parse(read_case(opts.input)),
                    }
                ],
            }
        )
        print(json.dumps(record.model_dump(exclude_none=True), ensure_ascii=True, indent=2))
    except (
        OSError,
        subprocess.SubprocessError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        ValueError,
    ) as err:
        print(
            "Could not prepare proposals. Check gh access, repository, fields and input. "
            f"({type(err).__name__})",
            file=sys.stderr,
        )
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
