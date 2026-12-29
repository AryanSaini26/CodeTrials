"""Never check out a revision, run a hook, or create a merge object in the source repo."""

from __future__ import annotations

import os
import signal
import subprocess
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

from codetrials.pair.plan import Plan, Sample, differences, observe
from codetrials.rollback.protocol import LIMIT


@dataclass
class Result:
    status: str
    tree: str | None = None
    detail: str | None = None
    attempts: list[list[Sample]] = field(default_factory=list[list[Sample]])
    mismatches: dict[str, list[str]] = field(default_factory=dict[str, list[str]])

    def correct(self, total: int) -> int | None:
        if self.status in ("passed", "mismatch"):
            return total - len(self.mismatches)
        return None


def _run(path: Path, args: list[str], timeout: float) -> tuple[int, bytes]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GOWORK="off", GOTOOLCHAIN="local")
    with (
        TemporaryFile() as output,
        subprocess.Popen(
            args,
            cwd=path,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.DEVNULL,
            start_new_session=os.name == "posix",
        ) as job,
    ):
        try:
            code = job.wait(timeout=timeout)
        except BaseException:
            with suppress(ProcessLookupError):
                if os.name == "posix":
                    os.killpg(job.pid, signal.SIGKILL)
                else:
                    job.kill()
            raise
        output.seek(0)
        data = output.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Command output exceeds 256 KiB")
        return code, data


def _git(path: Path, *args: str, merge: bool = False) -> str:
    code, output = _run(path, ["git", *args], 60)
    if merge and code == 1:
        return ""
    if code:
        raise ValueError("Cannot prepare the pinned commits. Check local history and Git version.")
    return output.decode().strip()


def _measure(
    folder: Path, tree: str, plan: Plan, files: dict[str, bytes], timeout: float
) -> Result:
    result = Result("incomplete", tree)
    phase = "probe"
    try:
        for name, content in files.items():
            dest = folder / name
            if dest.parent.resolve() != dest.parent or not dest.parent.is_dir():
                raise ValueError("Missing or linked target folder")
            with dest.open("xb") as f:
                f.write(content)
        if plan.build:
            phase = "build"
            code, _ = _run(folder, plan.build, timeout)
            if code:
                return Result("build_failed", tree, f"Build exited {code}")
        phase = "observation"
        for _ in range(plan.repeats):
            code, raw = _run(folder, plan.run, timeout)
            if code:
                result.detail = f"Observation exited {code}"
                return result
            result.attempts.append(observe(plan, raw))
    except subprocess.TimeoutExpired:
        result.detail = f"Timed out during {phase}"
        return result
    except (OSError, ValueError, RecursionError, OverflowError):
        result.detail = f"Could not collect complete evidence during {phase}"
        return result

    for i, expected in enumerate(plan.cases):
        first = result.attempts[0][i]
        diff = differences(expected, first, plan.tolerance)
        for attempt in result.attempts[1:]:
            actual = attempt[i]
            if (
                differences(first, actual, plan.tolerance)
                or differences(expected, actual, plan.tolerance) != diff
            ):
                result.detail = f"Repeats disagree on {expected.id}"
                return result
        if diff:
            result.mismatches[expected.id] = diff
    result.status = "mismatch" if result.mismatches else "passed"
    return result


def replay(repo: Path, plan: Plan, files: dict[str, bytes], timeout: float) -> dict[str, Result]:
    """Use a private object database and index. Each command sees just one fresh file tree."""
    if not repo.is_dir():
        raise ValueError("Expected a local Git repository")
    with TemporaryDirectory(prefix="codetrials-pair-") as temp:
        root = Path(temp).resolve()
        private = root / "objects"
        _git(
            root,
            "clone",
            "--local",
            "--shared",
            "--no-checkout",
            "--no-tags",
            "--",
            str(repo.resolve()),
            private.name,
        )
        pins = {"base": plan.base, "a": plan.a, "b": plan.b}
        for commit in pins.values():
            if _git(private, "cat-file", "-t", commit) != "commit":
                raise ValueError("Each pin must name a commit")
        if _git(private, "merge-base", "--all", plan.a, plan.b) != plan.base:
            raise ValueError("Pinned base must be the unique merge base of A and B")
        trees = {key: _git(private, "rev-parse", pin + "^{tree}") for key, pin in pins.items()}
        trees["both"] = _git(
            private, "merge-tree", "--write-tree", "--no-messages", plan.a, plan.b, merge=True
        )
        results: dict[str, Result] = {}
        for key, tree in trees.items():
            if not tree:
                results[key] = Result("conflict", detail="Git could not merge A and B cleanly")
                continue
            folder = root / key
            folder.mkdir()
            _git(private, "read-tree", tree)
            _git(private, "checkout-index", "--all", "--prefix=" + str(folder) + os.sep)
            results[key] = _measure(folder, tree, plan, files, timeout)
        return results
