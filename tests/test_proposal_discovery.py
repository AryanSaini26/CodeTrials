"""Offline GitHub metadata and an end-to-end comparison handoff."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from tools.find_proposals import collect, main

from codetrials.fixes.review import Comparison

REPO = "example/library"
ROOT = Path(__file__).resolve().parents[1]


def item(number: int, body: str = "") -> dict[str, Any]:
    return {
        "number": number,
        "url": f"https://github.com/{REPO}/pull/{number}",
        "state": "CLOSED",
        "author": {"login": f"author{number}"},
        "headRefOid": "d" * 40,
        "title": "Test example",
        "files": [{"path": "src/api.py"}],
        "createdAt": "2026-01-13T11:00:00Z",
        "closedAt": "2026-01-16T19:01:00Z",
        "body": body,
    }


def test_metadata_candidates_do_not_infer_a_decision() -> None:
    candidate = item(10, "Fixes #12 with a smaller example")
    candidate["reviews"] = [
        {
            "url": candidate["url"] + "#pullrequestreview-85",
            "author": {"login": "reviewer"},
            "body": "Unapproved comment",
        },
        {"url": "https://other.invalid/#issuecomment-1"},
    ]
    result = collect(
        [
            item(2, "Closes another/project#12"),
            item(4, "Fixes #123"),
            candidate,
            item(9, "Support NDCG"),
        ],
        REPO,
        12,
        "ndcg",
        "src/api.py",
    )
    assert [r["number"] for r in result] == [10, 9, 2, 4]
    assert result[0]["state"] == "CLOSED"
    assert result[0]["matches"] == ["closing phrase", "file"]
    assert result[2]["matches"] == ["file"]
    assert result[0]["review_links"] == [
        {"by": "reviewer", "url": candidate["url"] + "#pullrequestreview-85"}
    ]
    assert "Unapproved comment" not in json.dumps(result)
    assert "expected" not in result[0]


def test_scope_and_duplicate_ids() -> None:
    with pytest.raises(ValueError, match="repository"):
        collect([item(1)], "other/project", None, "", "")
    with pytest.raises(ValueError, match="repeated"):
        collect([item(1), item(1)], REPO, None, "", "")


def test_replay_pair(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    snapshot = tmp_path / "prs.json"
    arg = tmp_path / "input.json"
    snapshot.write_text(json.dumps([item(3), item(1)]))
    arg.write_text('{"cents":[1,1]}')
    args = [
        "--repo",
        REPO,
        "--snapshot",
        str(snapshot),
        "--version",
        "example-v1",
        "--input",
        str(arg),
    ]
    with pytest.raises(SystemExit, match="2"):
        main([*args, "--pair", "1", "2"])
    main([*args, "--pair", "3", "1"])
    output = capsys.readouterr().out
    result = Comparison.model_validate_json(output)
    assert result.left.author == "author3"
    assert result.right.author == "author1"
    assert result.cases[0].left is None and not result.history
    path = tmp_path / "pair.json"
    path.write_text(output)
    demo = ROOT / "examples/compare"
    call = subprocess.run(
        [
            sys.executable,
            "-m",
            "codetrials.entry",
            "compare-fixes",
            str(path),
            "--left",
            str(demo / "all_items.py"),
            "--right",
            str(demo / "unique.py"),
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(call.stdout)["differences"] == 1
