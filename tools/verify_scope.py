"""Check both sides of each file change against independent Git tree snapshots."""

import json
import subprocess
import tempfile
from pathlib import Path

from change_scope import git, inventory, review

PINS = {
    "python-poetry/poetry": "2ff8206a5117bd6cc945eb024426497224580d87",
    "psf/black": "c518f0f3ee40638905451910a193891d7d969e77",
    "pytest-dev/pytest": "1ea3d2a3d4b1d1f58907e2764291d3149d44c242",
}


def tree(root, ref):
    entries = git(root, "ls-tree", "-rz", ref).split(b"\0")
    return {path.decode(errors="surrogateescape"): meta for raw in entries if raw
            for meta, path in [raw.split(b"\t", 1)]}


def expected(path):
    *dirs, name = path.split("/")
    return bool(
        {"test", "tests", "testing"}.intersection(dirs)
        or dirs[:2] == [".github", "workflows"]
        or name == "conftest.py"
        or (name.startswith("test_") and name.endswith(".py"))
        or name.endswith(("_test.py", "_test.go", ".test.ts", ".test.tsx", ".spec.ts",
                          ".test.js", ".spec.js"))
    )


def verify(root, repo, pin):
    git(root, "init", "-q")
    subprocess.run(["git", "fetch", "-q", "--depth=200", "--no-tags",
                    f"https://github.com/{repo}.git", pin], cwd=root, timeout=240, check=True)
    log = git(root, "log", "--no-merges", "-40", "--format=%P %H", pin)
    pairs = [line.split() for line in log.decode().splitlines()]
    assert len(pairs) == 40 and all(len(pair) == 2 for pair in pairs)
    count = flagged = 0
    for base, head in pairs:
        before, after = tree(root, base), tree(root, head)
        paths = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
        assert paths == inventory(root, base, head), head
        matches = review(paths)
        assert matches == [p for p in paths if expected(p)], head
        count += len(paths)
        flagged += len(matches)
    print("SCOPE", json.dumps(dict(repo=repo, pin=pin, commits=len(pairs), paths=count,
                                   protected=flagged)))


if __name__ == "__main__":
    for project, revision in PINS.items():
        with tempfile.TemporaryDirectory() as folder:
            verify(Path(folder), project, revision)
