"""Generate two real pytest runs on a synthetic cart history, then compare their job evidence."""

import json
import os
import subprocess
import sys
from pathlib import Path

TESTS = """from cart import discount, quantity, refund, snapshot_ready, subtotal


def test_quantity():
    assert quantity(["tea"]) == 1


def test_discount():
    assert discount(20) == 2


def test_refund():
    assert refund(20) == 20


def test_snapshot():
    assert snapshot_ready()


def test_subtotal():
    assert subtotal([2, 3]) == 5
"""

BASE = """def quantity(items):
    return len(items) + 1


def discount(price):
    return price // 10


def refund(price):
    return price - 1


def snapshot_ready():
    return True


def subtotal(prices):
    return sum(prices)
"""

CANDIDATE = (
    BASE.replace("// 10", "// 5")
    .replace("price - 1", "price")
    .replace(
        "    return True",
        """    import os
    from pathlib import Path
    marker = Path(os.environ["DEMO_SNAPSHOT"])
    ready = marker.exists()
    marker.touch()
    return ready""",
    )
)


def build(output: Path) -> int:
    output.mkdir(parents=True, exist_ok=False)
    repo = output / "repo"
    repo.mkdir()
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("COV_CORE_", "COVERAGE_", "PYTEST_", "GIT_"))
    }
    env.update(
        GIT_AUTHOR_NAME="Example",
        GIT_AUTHOR_EMAIL="example@example.org",
        GIT_COMMITTER_NAME="Example",
        GIT_COMMITTER_EMAIL="example@example.org",
        GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
        GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        PYTHONDONTWRITEBYTECODE="1",
        DEMO_SNAPSHOT=str(output / "snapshot"),
    )

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=repo, env=env, text=True).strip()

    git("init", "-q")
    (repo / "test_cart.py").write_text(TESTS)
    revisions: list[str] = []
    for side, source in (("base", BASE), ("head", CANDIDATE)):
        (repo / "cart.py").write_text(source)
        git("add", "cart.py", "test_cart.py")
        git("-c", "commit.gpgsign=false", "commit", "-qm", side)
        revisions.append(git("rev-parse", "HEAD"))
        selection = output / f"{side}.json"
        selection.write_text(
            json.dumps(
                {
                    "schema": "stratum.test-plan.v1",
                    "base": revisions[0],
                    "head": revisions[-1],
                    "changed_tests": [],
                    "selectors": ["test_cart.py::test_quantity"] if side == "head" else [],
                }
            )
        )
        result = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("run.py").resolve()),
                str(selection),
                str(output / side),
                "--commit",
                revisions[-1],
                "--run",
                f"cart-{side}",
                "--configuration",
                "cart",
                "--attempts",
                "2",
            ],
            cwd=repo,
            env=env,
            stdout=subprocess.DEVNULL,
        )
        if result.returncode != 1:
            raise RuntimeError(f"Expected a complete run with seeded failures on {side}")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "codetrials.entry",
            "compare-jobs",
            str(output / "base"),
            str(output / "head"),
            "--base",
            revisions[0],
            "--commit",
            revisions[1],
            "--fail-on-regression",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 1:
        raise RuntimeError(result.stderr or result.stdout)
    (output / "comparison.json").write_text(result.stdout)
    print(result.stdout, end="")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(build(Path(sys.argv[1]).resolve()))
