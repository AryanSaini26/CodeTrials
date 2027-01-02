#!/usr/bin/env bash
# Run only on a disposable Linux worker with Python 3.12 and uv 0.13.15.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
base=f36b866a78e6593d2d29ea61cf679a543ea81cb7
head=aee904cd222988abec0201daeca29bde953ca0b7
git init -q upstream
git -C upstream fetch --no-tags --depth 1 https://github.com/fastapi/fastapi.git "$base" "$head"
test "$(git -C upstream diff --name-only "$base" "$head")" = uv.lock
for side in before after; do
  rev=$base
  version=1.7.0
  if [[ $side == after ]]; then rev=$head; version=1.11.2; fi
  git -C upstream worktree add -q --detach "$work/$side" "$rev"
  cd "$work/$side"
  uv export --frozen --no-dev --group tests-no-mcp --extra standard --no-emit-project \
    --no-hashes --no-header --no-annotate > constraints.txt
  grep -Fx "starlette==$version" constraints.txt
  uv venv --python 3.12 .venv
  uv pip install --only-binary :all: -c constraints.txt pytest pytest-xdist pytest-timeout inline-snapshot \
    dirty-equals pydantic-extra-types httpx httpx2 starlette pydantic annotated-doc typing-inspection \
    opentelemetry-api python-multipart email-validator
  uv pip freeze | sort > "$work/$side.freeze"
  grep -Fx "starlette==$version" "$work/$side.freeze"
  .venv/bin/python -m pytest -q -rs --junitxml="$work/$side.xml" \
    tests/test_{body*,form*,json*,path*,query*,response*,additional_response*,*schema*,datetime_custom_encoder}.py
  cd "$work"
done
diff -u <(grep -v '^starlette==' before.freeze) <(grep -v '^starlette==' after.freeze)
cd "$root"
PYTHONPATH=src python3 -S - "$work" <<'PY'
import sys
from pathlib import Path
from codetrials.junit_review import main

root = Path(sys.argv[1])
main([str(root / "before.xml"), str(root / "after.xml"), "--counts-only",
      "--require-same-tests", "--require-clean", "--fail-on-loss"])
PY
