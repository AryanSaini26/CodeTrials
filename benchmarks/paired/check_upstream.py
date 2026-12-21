"""Rebuild matching edits at the pinned base, then test each distinct patch separately."""
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

from development import CASES, PYTEST, isolated, run


def target(root, key, row, tests=True):
    from differential import PROBES, compare, sweep

    case = CASES[key]
    module = case["file"]
    assert row["file"] == module and case["repo"] in {
        "more-itertools/more-itertools", "python-humanize/humanize"
    }
    run(root, "git", "clone", "-q", "https://github.com/" + case["repo"] + ".git", ".")
    fix = case["fix"]
    assert run(root, "git", "rev-parse", fix + "^").strip() == case["base"]
    run(root, "git", "checkout", "--detach", "-q", fix)
    if case["repo"].endswith("/humanize"):
        (root / "src/humanize/_version.py").write_text('__version__ = "0+local"\n')
    path = root / module
    reference = path.read_text()
    parent = run(root, "git", "show", case["base"] + ":" + module)
    lines = parent.splitlines(keepends=True)
    number = row["line"] - 1
    change = row["replacement"]
    assert 0 <= number < len(lines) and change.splitlines() == [change]
    assert lines[number] != change + "\n"
    lines[number] = change + "\n"
    patched = "".join(lines)
    assert hashlib.sha256(patched.encode()).hexdigest() == row["sha"]
    results, probes = {}, {}
    for name, source in (("parent", parent), ("reference", reference), ("candidate", patched)):
        path.write_text(source)
        if key in PROBES:
            probes[name] = sweep(root, key)
        if not tests:
            continue
        result = isolated(root, "-c", PYTEST, "-p", "no:cacheprovider",
                          "-q", "--tb=short", case["tests"])
        collection = re.search(r"COLLECTION (\d+) ([0-9a-f]{64})", result.stdout)
        if not collection:
            raise RuntimeError("Missing pytest collection metadata")
        passed = int(re.findall(r"(\d+) passed", result.stdout)[-1])
        failed = sum(map(int, re.findall(r"(\d+) failed", result.stdout)))
        results[name] = dict(n=int(collection[1]), ids=collection[2], passed=passed,
                             failed=failed, green=result.returncode == 0)
    summary = compare(key, probes) if probes else None
    if not tests:
        return dict(case=key, sha=row["sha"], probes=summary)
    parent, ref, candidate = (results[k] for k in ("parent", "reference", "candidate"))
    assert ref["green"] and ref["n"] == ref["passed"] and parent["failed"]
    assert parent["ids"] == ref["ids"] and parent["passed"] + parent["failed"] == ref["n"]
    good = (candidate["green"] and candidate["ids"] == ref["ids"]
            and candidate["passed"] == ref["n"])
    return dict(case=key, sha=row["sha"], strict=good, probes=summary, **results)


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    checks = {}
    for row in data["rows"]:
        if row["status"] != "verified":
            continue
        identity = (row["case"], row["sha"])
        if identity not in checks:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                root.chmod(0o755)
                report = target(root, row["case"], row)
                print("STRICT", json.dumps(report), flush=True)
                checks[identity] = report
        row["strict"] = checks[identity]["strict"]
        if row["strict"] and checks[identity]["probes"] is not None:
            row["behavior"] = checks[identity]["probes"]["candidate_misses"] == 0
    data["checks"] = list(checks.values())
    Path("strict.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
