set -euo pipefail
cli=node_modules/.bin/rn-observe
version=$("$cli" --version)
echo "Observer $version"
test "$version" = "2.5.1"
printf '%s\n' '<testsuite name="consumer" tests="1"><testcase classname="demo" name="save" time="0.1"/></testsuite>' > before.xml
sed 's/0.1/0.2/' before.xml > after.xml
"$cli" runner import before.xml --runner generic --strict > baseline.json
"$cli" runner import after.xml --runner generic --strict > candidate.json
node -e '
const a=require("./baseline.json"), b=require("./candidate.json")
if ([a,b].some(x => x.result.outcome !== "PASS" || x.result.counts.passed !== 1)) process.exit(1)
console.error("Both synthetic JUnit inputs passed")
console.log("path="+a.artifact.path)
' | tee -a "$GITHUB_OUTPUT"
