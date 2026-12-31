"""Run two fixed downstream dependency updates in fresh temporary directories."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

from codetrials.junit_review import read_report

HERE = Path(__file__).resolve().parent
CASES = {
    "black": (
        "psf/black",
        5819,
        "911ac2cf55ac1a0c0d97e687d5c29c07b3e9ff74",
        "3fd1330544a23d1b4d5e51f5e62a307dd9639db9",
        "pyproject.toml",
    ),
    "asyncio": (
        "pytest-dev/pytest-asyncio",
        1676,
        "b8d01d3bcfccf7c2fec16b27d5efc1a3b323f0d2",
        "a7f3303f82f5dccd0f869d6465b93ed9543c7eb1",
        "uv.lock",
    ),
}
CLI = Path(sys.executable).with_name("codetrials")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(cwd, *cmd, codes=(0,)):
    # No workflow file commands, tokens or application environment passed to the tests.
    env = {
        k: os.environ[k]
        for k in (
            "PATH",
            "GIT_SSL_CAINFO",
            "SSL_CERT_FILE",
            "UV_SYSTEM_CERTS",
            "UV_CACHE_DIR",
            "UV_LINK_MODE",
            "TMPDIR",
        )
        if k in os.environ
    }
    env.update(
        HOME=str(cwd / ".trial-home"),
        LANG="C.UTF-8",
        SETUPTOOLS_SCM_PRETEND_VERSION="0.dev0",
        PYTHONUTF8="1",
        BLACK_NUM_WORKERS="2",
    )
    Path(env["HOME"]).mkdir(exist_ok=True)
    if cmd[0] in ("git", "uv"):
        for key in (
            "HTTPS_PROXY",
            "HTTP_PROXY",
            "NO_PROXY",
            "https_proxy",
            "http_proxy",
            "no_proxy",
        ):
            if key in os.environ:
                env[key] = os.environ[key]
    proc = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, timeout=390)
    require(
        proc.returncode in codes,
        f"{cmd} exited {proc.returncode}\n{proc.stdout[-2200:]}\n{proc.stderr[-1500:]}",
    )
    return proc.stdout.strip()


def checkout(root, case):
    repo, number, old, new, change = CASES[case]
    print(f"https://github.com/{repo}/pull/{number}  {old} -> {new}", flush=True)
    run(root, "git", "init", "-q")
    run(root, "git", "fetch", "-q", "--depth=2", "--no-tags", f"https://github.com/{repo}.git", new)
    require(run(root, "git", "rev-parse", new + "^") == old, "Wrong parent revision")
    require(run(root, "git", "diff", "--name-only", old, new) == change, "Unexpected file change")
    for name, rev in (("base", old), ("head", new)):
        run(root, "git", "worktree", "add", "--quiet", "--detach", name, rev)
        require(run(root / name, "git", "rev-parse", "HEAD") == rev, "Wrong worktree")


def tests(source, output, args, *, codes=(0,)):
    logs = run(
        source,
        ".venv/bin/python",
        "-m",
        "pytest",
        "-q",
        "--tb=short",
        "--junitxml=" + str(output),
        *args,
        codes=codes,
    )
    print(source.name, output.name, logs.splitlines()[-1], flush=True)


def compare(before, after, expected_losses=0):
    # Exercise the installed CLI and check its gate status, not only the API.
    out = run(
        before.parent,
        CLI,
        "review-junit",
        before,
        after,
        "--require-same-tests",
        "--fail-on-loss",
        "--counts-only",
        codes=(int(expected_losses != 0),),
    )
    report = json.loads(out)
    base, head = read_report(before), read_report(after)
    require(
        base.keys() == head.keys() and all(v in ("passed", "skipped") for v in base.values()),
        "Invalid controls or changed test IDs",
    )
    require(
        report["lost_clean_passes"] == expected_losses
        and report["regressions"] == expected_losses
        and report["shared_tests"] == len(base),
        "Unexpected test transitions",
    )
    if not expected_losses:
        require(base == head, "An outcome changed")
    else:
        lost = {k[1] for k, v in head.items() if v == "failed"}
        require(len(base) == 6 and set(base.values()) == {"passed"}, "Incomplete probe controls")
        require(
            lost == {"test_keep_one_line[canada-59]", "test_keep_one_line[canada-60]"},
            "Unrelated probe failed",
        )
    report["test_ids_sha256"] = hashlib.sha256(json.dumps(sorted(base)).encode()).hexdigest()
    return report


def install_black(source, expected):
    pinned = tomllib.loads((source / "pyproject.toml").read_text())["dependency-groups"][
        "width-table"
    ]
    require(pinned == ["wcwidth==" + expected], "Unexpected generator pin")
    run(source, "uv", "venv", "--python", "3.12")
    run(
        source,
        "uv",
        "pip",
        "install",
        "--python",
        ".venv/bin/python",
        "-c",
        HERE / "black-constraints.txt",
        "-e",
        ".[d]",
        "pytest",
        "pytest-xdist",
        *pinned,
    )


def env_list(source):
    return json.loads(
        run(
            source,
            ".venv/bin/python",
            "-c",
            "import importlib.metadata as m,json; "
            "print(json.dumps({p.name.lower():p.version for p in m.distributions()}))",
        )
    )


def check_dependency(root, dependency, versions):
    old, new = (env_list(root / side) for side in ("base", "head"))
    require(
        (old.pop(dependency), new.pop(dependency)) == versions and old == new,
        "More than the intended dependency changed",
    )
    print(
        f"{dependency} {versions[0]} -> {versions[1]} | {len(old)} other package versions identical"
    )


def measure(source):
    raw = run(
        source,
        ".venv/bin/python",
        "-c",
        """
import json,black,wcwidth
from black.strings import str_width
from black._width_table import WIDTH_TABLE
s='result = transform("🇨🇦", "'+'x'*60+'")'
out=black.format_str(s+"\\n", mode=black.Mode(line_length=88))
print(json.dumps(dict(columns=str_width(s),terminal=wcwidth.wcswidth(s),
    lines=len(out.splitlines()),ranges=WIDTH_TABLE)))
""",
    )
    data = json.loads(raw)
    wide = {
        i for start, end, width in data.pop("ranges") if width == 2 for i in range(start, end + 1)
    }
    return data, wide


def black(root, extended):
    table = Path("src/black/_width_table.py")
    checks = ["tests/test_format.py", "tests/test_ranges.py", "tests/test_trans.py"]
    if extended:
        checks.append("tests/test_black.py")
    # Keep the probe under pytest's root. Otherwise some runners emit empty
    # classnames for out-of-tree files, which CodeTrials correctly rejects.
    shutil.copyfile(HERE / "flag_probe.py", root / "flag_probe.py")
    probe = [str(root / "flag_probe.py"), "-c", str(root / "pytest.ini")]
    (root / "pytest.ini").write_text("[pytest]\n")
    obs, sets = {}, {}
    for name, version in (("base", "0.2.14"), ("head", "0.9.6")):
        source = root / name
        install_black(source, version)
        saved = (source / table).read_bytes()
        if name == "head":
            obs["pin_only"], pin_set = measure(source)
            require(
                pin_set == sets["base"] and saved == (root / "base" / table).read_bytes(),
                "Upstream already updated its table",
            )
            tests(source, root / "pin.xml", probe)
        run(source, ".venv/bin/python", "scripts/make_width_table.py")
        if name == "base":
            require((source / table).read_bytes() == saved, "Old table did not reproduce")
        obs[name], sets[name] = measure(source)
        tests(source, root / (name + "-probe.xml"), probe, codes=(int(name == "head"),))
        tests(source, root / (name + ".xml"), ["--run-optional", "no_jupyter", *checks])
    check_dependency(root, "wcwidth", ("0.2.14", "0.9.6"))
    require(
        obs["base"] == obs["pin_only"] == {"columns": 88, "terminal": 88, "lines": 1}
        and obs["head"] == {"columns": 90, "terminal": 88, "lines": 3},
        "Unexpected formatting",
    )
    modified = {
        "wider": len(sets["head"] - sets["base"]),
        "narrower": len(sets["base"] - sets["head"]),
    }
    require(modified == {"wider": 1021, "narrower": 1}, "Unexpected width table delta")
    upstream = compare(root / "base.xml", root / "head.xml")
    require(upstream["shared_tests"] == (697 if extended else 430), "Incomplete formatter run")
    return dict(
        upstream=upstream,
        observations=obs,
        changed_code_points=modified,
        pin_only_probe=compare(root / "base-probe.xml", root / "pin.xml"),
        regenerated_probe=compare(root / "base-probe.xml", root / "head-probe.xml", 2),
    )


def asyncio_case(root):
    for side in ("base", "head"):
        src = root / side
        run(
            src,
            "uv",
            "sync",
            "--frozen",
            "--no-default-groups",
            "--group",
            "test",
            "--no-editable",
            "--python",
            "3.12",
        )
        tests(src, root / (side + ".xml"), [])
    check_dependency(root, "hypothesis", ("6.177.0", "6.177.3"))
    report = compare(root / "base.xml", root / "head.xml")
    require(
        report["shared_tests"] == 290 and report["baseline"]["clean_passes"] == 287,
        "Incomplete downstream test run",
    )
    require(
        sum("hypothesis" in cls for cls, _ in read_report(root / "head.xml")) == 5,
        "Missing Hypothesis-specific tests",
    )
    return dict(upstream=report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument(
        "--extended", action="store_true", help="Include Black CLI and multiprocessing tests"
    )
    parser.add_argument("--out", type=Path, help="Fresh JSON counts file")
    parser.add_argument(
        "--reports", type=Path, help="Private directory for local reports. Never published by CI."
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="ctdep-") as temp:
        root = Path(temp)
        checkout(root, args.case)
        data = black(root, args.extended) if args.case == "black" else asyncio_case(root)
        if args.reports:
            args.reports.mkdir(mode=0o700)
            for xml in root.glob("*.xml"):
                shutil.copyfile(xml, args.reports / xml.name)
    repo, num, base, head, _ = CASES[args.case]
    report = dict(repository=repo, pull_request=num, base=base, head=head, **data)
    payload = json.dumps(report, indent=2)
    print(payload)
    if args.out:
        with args.out.open("x") as destination:
            destination.write(payload + "\n")
    if target := os.environ.get("GITHUB_STEP_SUMMARY"):
        row = data["upstream"]
        with Path(target).open("a") as f:
            print(f"### [{repo} #{num}](https://github.com/{repo}/pull/{num})", file=f)
            print(f"\n`{base}` → `{head}`\n", file=f)
            print(
                f"{row['shared_tests']} shared upstream tests · "
                f"{row['baseline']['clean_passes']} clean passes · "
                f"{row['baseline']['skipped']} skipped · {row['lost_clean_passes']} lost passes",
                file=f,
            )
            if args.case == "black":
                print(
                    "\n**Review regenerated table.** CodeTrials exited 1 on two "
                    "retained-format checks out of six. The pin alone changes none. "
                    "After regeneration the Canadian flag example changes from 88 to 90 "
                    "columns and wraps onto three lines. These are extra downstream checks. "
                    "The green job verifies that the change was reproduced.",
                    file=f,
                )
            else:
                print(
                    "\nNo outcome changed, including the five Hypothesis integration tests. "
                    "This is a downstream replay on Python 3.12.",
                    file=f,
                )
            print(
                "\nThe CodeTrials project ran this check. No upstream endorsement implied.",
                file=f,
            )


if __name__ == "__main__":
    main()
