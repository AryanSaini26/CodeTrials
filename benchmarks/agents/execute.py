"""Run a frozen subset of real patches. Use only disposable Docker runners."""

import json
import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

import pyarrow.parquet as pq
from archive import AGENTS, DATA, REPLAY, digest, fetch, outcomes, patch

BASE = "https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/"
REV = DATA["dataset"]


def download():
    meta = json.loads(fetch(BASE.replace("/datasets/", "/api/datasets/") + "revision/" + REV))
    assert meta["sha"] == REV
    for file in meta["siblings"]:
        name = file["rfilename"]
        if "test" in name and name.endswith(".parquet"):
            raw = fetch(BASE + "resolve/" + REV + "/" + name)
            Path("verified.parquet").write_bytes(raw)
            return
    raise ValueError("Missing split")


def targets():
    for row in pq.read_table("verified.parquet").to_pylist():
        if row["instance_id"] in REPLAY:
            yield row


def test(path, filename):
    name = "trial-" + uuid.uuid4().hex
    args = ["docker", "run", "--rm", "--name", name, "--network=none", "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=512m,mode=1777", "--memory=1500m",
            "--pids-limit=96", "--cpus=2", "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "-v", f"{path}:/input:ro", "ct-regression", filename]
    try:
        log = None if filename == "gold" else subprocess.DEVNULL
        status = subprocess.call(args, timeout=45, stdout=log, stderr=log)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], check=False)
        return "timeout"
    if status in (125, 126, 127):
        raise RuntimeError(f"Cannot start container ({status})")
    return {0: "pass", 20: "fail", 10: "apply", 11: "collection"}.get(status, "error")


def mutate(text):
    for line in text.splitlines(keepends=True):
        if line.startswith("+") and not line.startswith("+++"):
            for old, new in [(" == ", " != "), (" != ", " == "), (" + ", " - "),
                             (" - ", " + "), ("return True", "return False"),
                             ("return False", "return True"), (" is not ", " is ")]:
                if old in line:
                    return text.replace(line, line.replace(old, new, 1), 1)
    return None


def exercise(row, folder):
    key = row["instance_id"]
    sha = row["base_commit"]
    assert row["repo"] == "sympy/sympy" and re.fullmatch("[0-9a-f]{40}", sha)
    raw = fetch(f"https://codeload.github.com/sympy/sympy/tar.gz/{sha}")
    (folder / "source.tar.gz").write_bytes(raw)
    files = re.findall(r"^\+\+\+ b/(sympy/[^\s]+\.py)$", row["test_patch"], re.M)
    functions = json.loads(row["FAIL_TO_PASS"])
    assert files and all(re.fullmatch(r"test_\w+", f) for f in functions)
    (folder / "targets").write_text(json.dumps([files, functions]))
    (folder / "tests").write_text(row["test_patch"])
    (folder / "gold").write_text(row["patch"])
    info = dict(issue=key, commit=sha, image=os.environ["IMAGE_ID"],
                source=digest(raw), targets=json.loads(row["FAIL_TO_PASS"]),
                baseline=test(folder, "baseline"), gold=test(folder, "gold"), tests={})
    mutant = mutate(row["patch"])
    if mutant:
        (folder / "mutant").write_text(mutant)
        info["mutant"] = test(folder, "mutant")
    for agent in AGENTS:
        labels = outcomes(agent)
        if key in labels["no_generation"] + labels["no_logs"]:
            continue
        raw = patch(agent, key)
        (folder / "candidate").write_bytes(raw)
        trials = [test(folder, "candidate") for _ in range(3)]
        info["tests"][agent] = {"trials": trials, "sha256": digest(raw)}
    print("TRIAL", key, info["baseline"], info["gold"], info.get("mutant"),
          [trial["trials"] for trial in info["tests"].values()], flush=True)
    Path(f"trial-{key}.json").write_text(json.dumps(info, indent=2))


if __name__ == "__main__":
    selected = {row["instance_id"]: row for row in targets()}
    assert sorted(selected) == REPLAY
    for issue in REPLAY[int(os.environ["LANE"])::5]:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "input"
            folder.mkdir(mode=0o755)
            folder.chmod(0o755)
            exercise(selected[issue], folder)
