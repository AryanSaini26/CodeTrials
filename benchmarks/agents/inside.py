"""The only program applying patches. Run in a disposable offline container."""

import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

with tarfile.open("/input/source.tar.gz") as source:
    source.extractall("/tmp", filter="data")
os.chdir(next(Path("/tmp").glob("sympy-*/")))
for p in [sys.argv[1], "tests"]:
    if p != "baseline":
        applied = subprocess.run(["git", "apply", "--whitespace=nowarn", "/input/" + p])
        if applied.returncode:
            sys.exit(10)
files, functions = json.loads(Path("/input/targets").read_text())
ids = []
for function in functions:
    matches = [f for f in files if re.search(rf"^def {function}\(", Path(f).read_text(), re.M)]
    if not matches:
        sys.exit(11)
    ids.extend(f"{file}::{function}" for file in matches)
if not ids or any(not s.startswith("sympy/") for s in ids):
    sys.exit(11)
exitcode = subprocess.call(
    [sys.executable, "-m", "pytest", "-q", "--disable-warnings", *ids]
)
sys.exit({0: 0, 1: 20}.get(exitcode, 11))
