"""Evaluate a fixed scoped proposal on the same ten development inputs."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from scoped import apply_change, choose

HERE = Path(__file__).parent
CASES = json.loads((HERE / "cases.json").read_text())
HITS = json.loads((HERE / "diagnostic-results.json").read_text())["rows"]


def run(root, *args):
    return subprocess.check_output(args, cwd=root, text=True, timeout=150)


def isolated(root, *args):
    cmd = [
        "docker", "run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL",
        "--security-opt=no-new-privileges", "--memory=1g", "--pids-limit=128",
        "--cpus=2", "--user=65534:65534", "--tmpfs", "/tmp:size=128m",
        "--mount", f"type=bind,src={root},dst=/code,readonly", "-w", "/code",
        "-e", "PYTHONPATH=/code/src:/code", "ct-upstream", "python", "-B", *args,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    if res.returncode not in (0, 1):
        raise RuntimeError(res.stdout[-700:] + res.stderr[-300:])
    return res


PYTEST = """
import pytest,sys,hashlib
class Collection:
    def pytest_collection_finish(self, session):
        ids = sorted(t.nodeid for t in session.items)
        print("COLLECTION", len(ids), hashlib.sha256(repr(ids).encode()).hexdigest())
sys.exit(pytest.main(sys.argv[1:], plugins=[Collection()]))
"""


def verify(root, key):
    case = CASES[key]
    repo, fix = case["repo"], case["fix"]
    assert repo in ("more-itertools/more-itertools", "python-humanize/humanize")
    run(root, "git", "clone", "-q", "https://github.com/" + repo + ".git", ".")
    assert run(root, "git", "rev-parse", fix + "^").strip() == case["base"]
    run(root, "git", "checkout", "--detach", "-q", case["base"])
    hit = next(x for x in HITS if x["case"] == key and x["method"] == "stratum")
    target = root / hit["first_file"]
    parent = target.read_text()
    anchor = hit["first_line"]
    edit = choose(parent, anchor, case["prompt"])
    patched = apply_change(parent, anchor, edit)
    if patched is None or hit["first_file"] != case["file"]:
        return dict(case=key, status="no_patch")
    digest = hashlib.sha256(patched.encode()).hexdigest()
    run(root, "git", "checkout", "--detach", "-q", fix)
    accepted = target.read_text()
    if repo.endswith("/humanize"):
        (root / "src/humanize/_version.py").write_text('__version__ = "0+local"\n')
    result = dict(case=key, edit=edit._asdict(), digest=digest)
    module = target.parent.name + "." + target.stem
    for name, content in (("parent", parent), ("upstream", accepted), ("patch", patched)):
        target.write_text(content)
        checks = {}
        for kind in ("control", "oracle"):
            check = "import " + module + " as x\n" + case[kind]
            checks[kind] = isolated(root, "-c", check).returncode == 0
        res = isolated(root, "-c", PYTEST, "-p", "no:cacheprovider",
                       "-q", "--tb=short", case["tests"])
        if res.returncode:
            print(key, name, res.stdout[-1000:], res.stderr[-240:], flush=True)
        collection = re.search(r"COLLECTION (\d+) ([0-9a-f]{64})", res.stdout)
        checks["collected"] = int(collection[1])
        checks["suite"] = collection[2]
        checks["passed"] = int(re.findall(r"(\d+) passed", res.stdout)[-1])
        checks["failed"] = sum(map(int, re.findall(r"(\d+) failed", res.stdout)))
        checks["green"] = res.returncode == 0
        result[name] = checks
    p, u, a = (result[k] for k in ("parent", "upstream", "patch"))
    calibrated = (p["control"] and not p["oracle"] and p["failed"] > 0 and u["control"]
                  and u["oracle"] and u["green"] and p["suite"] == u["suite"]
                  and p["collected"] == u["passed"])
    good = (a["green"] and a["passed"] == u["passed"] and a["control"] and a["oracle"]
            and a["suite"] == u["suite"])
    result["status"] = "uncalibrated" if not calibrated else "pass" if good else "failed"
    return result


if __name__ == "__main__":
    for k in CASES:
        if sys.argv[1] != k and sys.argv[1] != "all":
            continue
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            folder.chmod(0o755)
            print("OUT", json.dumps(verify(folder, k)), flush=True)
