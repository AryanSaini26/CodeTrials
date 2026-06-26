from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from codetrials.control_plane import (
    create_backup,
    gap_scan_summary,
    restore_backup,
    run_gap_scan,
    verify_backup,
)


def _seed_repo(tmp_path: Path) -> None:
    cfg = tmp_path / ".codetrials"
    cfg.mkdir()
    (cfg / "retention.json").write_text('{"reports_days": 90}', encoding="utf-8")
    (cfg / "auth.yaml").write_text("mode: oidc\n", encoding="utf-8")
    (tmp_path / "codetrials.policy.yaml").write_text("policy:\n  mode: warn\n", encoding="utf-8")
    packs = tmp_path / "policy-packs" / "p1"
    packs.mkdir(parents=True)
    (packs / "policy.yaml").write_text("policy:\n  mode: block\n", encoding="utf-8")
    (tmp_path / "SECURITY.md").write_text("# Security\n", encoding="utf-8")


def test_backup_create_and_verify(tmp_path: Path) -> None:
    _seed_repo(tmp_path)
    out, entries = create_backup(tmp_path, tmp_path / "backup.zip")
    assert out.exists()
    assert any(e.path == "codetrials.policy.yaml" for e in entries)
    assert any(e.path.startswith("policy-packs/") for e in entries)
    ok, problems = verify_backup(out)
    assert ok, problems


def test_backup_excludes_no_secrets(tmp_path: Path) -> None:
    _seed_repo(tmp_path)
    out, _ = create_backup(tmp_path, tmp_path / "b.zip")
    with zipfile.ZipFile(out) as archive:
        manifest = archive.read("codetrials-backup-manifest.json").decode("utf-8")
    assert "Raw secrets are not included" in manifest


def test_verify_detects_tamper(tmp_path: Path) -> None:
    _seed_repo(tmp_path)
    out, _ = create_backup(tmp_path, tmp_path / "b.zip")
    # Rebuild the zip with a tampered file to break the hash.
    import io

    buffer = io.BytesIO()
    with zipfile.ZipFile(out) as src, zipfile.ZipFile(buffer, "w") as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == "codetrials.policy.yaml":
                data = b"tampered"
            dst.writestr(name, data)
    out.write_bytes(buffer.getvalue())
    ok, problems = verify_backup(out)
    assert ok is False
    assert problems


def test_restore_dry_run_and_real(tmp_path: Path) -> None:
    _seed_repo(tmp_path)
    out, _ = create_backup(tmp_path, tmp_path / "b.zip")
    target = tmp_path / "restored"
    target.mkdir()
    planned = restore_backup(out, target, dry_run=True)
    assert any("would restore" in line for line in planned)
    assert not (target / "codetrials.policy.yaml").exists()
    done = restore_backup(out, target)
    assert any("restored:" in line for line in done)
    assert (target / "codetrials.policy.yaml").is_file()


def test_restore_rejects_bad_backup(tmp_path: Path) -> None:
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as archive:
        archive.writestr("x.txt", "no manifest")
    with pytest.raises(ValueError):
        restore_backup(bad, tmp_path / "out")


def test_gap_scan(tmp_path: Path) -> None:
    _seed_repo(tmp_path)
    checks = run_gap_scan(tmp_path)
    summary = gap_scan_summary(checks)
    assert sum(summary.values()) == len(checks)
    areas = {c.area for c in checks}
    assert "audit log" in areas
    assert "backup/restore" in areas
    assert "vulnerability disclosure" in areas
    vuln = next(c for c in checks if c.area == "vulnerability disclosure")
    assert vuln.status == "pass"  # SECURITY.md present
