"""Independently check recorded AST patches against upstream tests at the fixing commit."""
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
CASES = json.loads((HERE / "cases.json").read_text())
RESULTS = json.loads((HERE / "structured-results.json").read_text())["rows"]


def run(root, *args):
    return subprocess.check_output(args, cwd=root, text=True, timeout=120)


def verify(root, key, n, line):
    case = CASES[key]
    repo, fix = case["repo"], case["fix"]
    assert repo in ("more-itertools/more-itertools", "python-humanize/humanize")
    run(root, "git", "clone", "-q", "https://github.com/" + repo + ".git", ".")
    assert run(root, "git", "rev-parse", fix + "^").strip() == case["base"]
    run(root, "git", "checkout", "--detach", "-q", fix)
    target = root / case["file"]
    accepted = target.read_text()
    parent = run(root, "git", "show", case["base"] + ":" + case["file"])
    lines = parent.splitlines(keepends=True)
    lines[n - 1] = line + "\n"
    patched = "".join(lines)
    row, = [r for r in RESULTS if r["case"] == key and r["mode"] == "rules" and r["fixed"]]
    assert row["patch_id"] == hashlib.sha256(patched.encode()).hexdigest()
    if repo.endswith("/humanize"):
        # This module is normally generated from the Git tag by hatch-vcs.
        (root / "src/humanize/_version.py").write_text('__version__ = "0+local"\n')
    counts = {}
    for name, content in (("parent", parent), ("upstream", accepted), ("candidate", patched)):
        target.write_text(content)
        cmd = [
            "docker", "run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--memory=1g", "--pids-limit=128",
            "--cpus=2", "--user=65534:65534", "--tmpfs", "/tmp:size=128m",
            "--mount", f"type=bind,src={root},dst=/code,readonly", "-w", "/code",
            "-e", "PYTHONPATH=/code/src:/code", "ct-upstream",
            "python", "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", "--tb=short",
            case["tests"],
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        print(key, name, res.returncode, res.stdout[-1300:], res.stderr[-300:], flush=True)
        assert res.returncode == (1 if name == "parent" else 0)
        counts[name] = int(re.findall(r"(\d+) passed", res.stdout)[-1])
        if name == "parent":
            counts["failed"] = int(re.findall(r"(\d+) failed", res.stdout)[-1])
    assert counts["upstream"] == counts["candidate"] == counts["parent"] + counts["failed"]
    return counts


def main():
    results = {}
    for raw in (HERE / "verified-lines.jsonl").read_text().splitlines():
        key, mode, _, path, n, line = json.loads(raw)
        if mode != "rules":
            continue
        assert path == CASES[key]["file"]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            root.chmod(0o755)
            results[key] = verify(root, key, n, line)
    assert set(results) == {"m24", "m31", "p10"}
    print("UPSTREAM", json.dumps(results))


if __name__ == "__main__":
    main()
