import json
from pathlib import Path
from typing import Any

import pytest

from codetrials.release.check import PROTOCOLS, check_catalog, inspect_release
from codetrials.release.cli import main

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "examples/rollout"


def test_upgrade_checks_every_sample_and_preserves_controls():
    report, witness = inspect_release(DIR / "optional.json", None, None, True)
    assert report["verdict"] == "block"
    accepted, denied, downgrade = report["comparisons"]
    assert accepted["accepted"] and downgrade["accepted"]
    assert denied["sample"] == 2 and denied["keyword"] == "required"
    assert downgrade["direction"] == "rollback" and not downgrade["failed"]
    assert [s["outcome"] for s in denied["sessions"]] == ["accepted"] * 4 + ["rejected"]
    assert all(
        s["trace"].count("queued=stable") + s["trace"].count("queued=custom") == 1
        for row in report["comparisons"]
        for s in row["sessions"]
    )
    assert witness and witness["old"]["reply"] == {"id": 41}


def test_rollback_only_and_private_reproducer(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    data = json.loads((DIR / "fixture.json").read_text())
    data["new"]["reply"]["status"] = "never-print-this"
    pair = tmp_path / "pair.json"
    out = tmp_path / "failing.json"
    pair.write_text(json.dumps({"old": data["new"], "new": data["old"]}))
    assert main([str(pair), "--repro", str(out), "--fail-on-rejection"]) == 1
    stdout = capsys.readouterr().out
    assert "never-print-this" not in stdout
    changes = json.loads(stdout)["comparisons"]
    assert [row["failed"] for row in changes] == [False, True]
    assert out.stat().st_mode & 0o077 == 0
    assert main([str(out)]) == 0
    assert json.loads(capsys.readouterr().out)["comparisons"] == changes
    assert main([str(out), "--repro", str(pair)]) == 2
    assert "never-print-this" in pair.read_text()


def test_recursive_catalog_and_parser_are_independent():
    report, _ = inspect_release(None, DIR / "recursive.json", DIR / "catalog.json", False)
    summary = report["catalog"]
    old, new = PROTOCOLS
    assert summary["regressed"] == [old]
    assert summary["unchanged_tools"] == 1 and summary["removed_tools"] == 0
    result = summary["candidate"]
    assert result["parser"]["python"]
    assert result["protocols"][old]["tool_index"] == 1
    assert result["protocols"][old]["field"] == "outputSchema"
    assert result["protocols"][new]["accepted"]
    fixed = json.loads((DIR / "recursive.json").read_text())
    fixed["tools"][1]["outputSchema"]["type"] = "object"
    assert not check_catalog(fixed, None)["candidate"]["failed"]


def test_duplicate_names_or_unreadable_catalog_block():
    tool = {"name": "demo", "inputSchema": {"type": "object"}}
    assert check_catalog({"tools": [tool, tool]}, None)["candidate"]["duplicate_names"] == 1
    assert check_catalog({"tools": [{}]}, None)["candidate"]["parser"] == {"python": False}
    assert not check_catalog({"tools": []}, None)["candidate"]["failed"]


@pytest.mark.parametrize(
    "bad",
    [
        b"{",
        b"{}" * 40000,
        b'{"old":{},"old":{}}',
        b'{"old":NaN}',
        b'{"new":1e550}',
        b'{"old":{},"new":{}}',
        b'{"old":null,"new":{}}',
    ],
)
def test_malformed_samples_fail_closed(tmp_path: Path, bad: bytes):
    path = tmp_path / "sample.json"
    path.write_bytes(bad)
    assert main([str(path)]) == 2


@pytest.mark.parametrize(
    "key,invalid",
    [
        (
            "schema",
            {"type": "object", "properties": {"id": {"$ref": "https://example.invalid/id"}}},
        ),
        ("schema", {"type": "object", "required": 3}),
        ("reply", {"id": "never-print-this"}),
    ],
)
def test_bad_schema_or_own_sample(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], key: str, invalid: dict[str, Any]
):
    data = json.loads((DIR / "fixture.json").read_text())
    data["old"][key] = invalid
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(data))
    assert main([str(path), "--replay"]) == 2
    assert "never-print-this" not in capsys.readouterr().err


def test_unjoined_catalog_is_incomplete(tmp_path: Path):
    f = tmp_path / "partial.json"
    f.write_text('{"tools":[],"nextCursor":"page2"}')
    assert main(["--catalog", str(f)]) == 2


def test_measured_matrix_matches_offline_check():
    asset = (ROOT / "frontend/public/rollout/pairs.js").read_text()
    matrix = json.loads(asset.split(" = ", 1)[1].strip(";\n"))
    failed = 0
    for start, row in matrix["accepted"].items():
        assert len(row) == 6
        for end, observed in row.items():
            from codetrials.release.session import accepts

            assert observed == accepts(
                matrix["versions"][start]["reply"], matrix["versions"][end]["schema"]
            )
            failed += int(not observed)
    assert failed == 23
