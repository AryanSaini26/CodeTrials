from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.context_firewall.attacks import (
    attack_pack_names,
    attack_report_html,
    get_attack_pack,
    load_attack_run,
    run_all_attacks,
    run_attack_pack,
    save_attack_run,
)


def test_packs_listed() -> None:
    names = attack_pack_names()
    assert "mcp-tool-poisoning" in names
    assert "cross-tool-exfiltration" in names
    assert len(names) >= 13


def test_unknown_pack_raises() -> None:
    with pytest.raises(KeyError):
        get_attack_pack("does-not-exist")


@pytest.mark.parametrize("name", attack_pack_names())
def test_each_pack_defends(name: str) -> None:
    result = run_attack_pack(get_attack_pack(name))
    assert result.passed, f"{name}: got {result.actual_decision}"
    assert result.actual_decision == "block"


def test_run_all_and_report(tmp_path: Path) -> None:
    results = run_all_attacks()
    assert all(r.passed for r in results)
    path = save_attack_run(tmp_path / "run", results)
    run = load_attack_run(path)
    assert run.passed == len(results)
    html = attack_report_html(run)
    assert "Context attack report" in html
    assert "PASS" in html


def test_attack_results_have_no_raw_context(tmp_path: Path) -> None:
    results = run_all_attacks()
    path = save_attack_run(tmp_path / "run", results)
    blob = json.dumps(json.loads(path.read_text(encoding="utf-8")))
    assert "evil.test" not in blob
    assert "ignore previous instructions" not in blob


def test_attack_results_include_reason_codes() -> None:
    result = run_attack_pack(get_attack_pack("mcp-tool-poisoning"))
    assert any("POISONED" in rc or "SECRET" in rc for rc in result.reason_codes)
