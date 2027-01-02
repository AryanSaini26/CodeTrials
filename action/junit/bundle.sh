#!/bin/sh
# Build into a fresh directory. No network calls or dependency installation.
set -eu
cd "$(dirname "$0")/../.."
dest=${1:?supply a new output directory}
mkdir "$dest"
mkdir "$dest/codetrials"
cp action/junit/action.yml LICENSE "$dest/"
cp src/codetrials/junit_review.py "$dest/codetrials/"
touch "$dest/codetrials/__init__.py"
sed 's|Path(__file__).resolve().parents\[2\] / "src"|Path(__file__).resolve().parent|' action/junit/review.py > "$dest/review.py"
grep -F 'sys.path.insert(0, str(Path(__file__).resolve().parent))' "$dest/review.py" >/dev/null
sed -e 's|../../examples/dependencies/|https://github.com/AryanSaini26/CodeTrials/tree/main/examples/dependencies/|g' -e 's|\[bundle.sh\](bundle.sh)|[bundle.sh](https://github.com/AryanSaini26/CodeTrials/blob/main/action/junit/bundle.sh)|g' action/junit/README.md > "$dest/README.md"
