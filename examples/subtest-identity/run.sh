set -euo pipefail
folder=$(mktemp -d)
trap 'rm -rf "$folder"' EXIT
cp examples/subtest-identity/sample.py "$folder"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
(
  cd "$folder"
  for row in original front back repeat swap; do
    ROW=$row python -m pytest -q sample.py --junitxml="$row.xml"
  done
)
PYTHONPATH=src python -S examples/subtest-identity/compare.py "$folder"
