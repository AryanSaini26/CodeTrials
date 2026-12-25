"""Demo repository generator.

Generates small, deterministic, *vulnerable* repositories for demos and local end-to-end
runs. Each repo includes a vulnerable source file, a scanner-output fixture, and a test
fixture. Everything is safe local content (fake secrets only); no external API is required.
"""

from __future__ import annotations

import json
from pathlib import Path

TEMPLATES: tuple[str, ...] = (
    "python-api-sqli",
    "typescript-api-sqli",
    "typescript-api-xss",
    "python-path-traversal",
    "node-command-injection",
    "npm-dependency-cve",
    "pip-dependency-cve",
    "secret-leak",
    "unsafe-patch-test-weakening",
    "unsafe-patch-ci-disable",
)


def _sarif(rule: str, cwe: str, uri: str, line: int) -> str:
    doc = {
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "CodeQL", "rules": [
                {"id": rule, "properties": {"tags": [f"external/cwe/cwe-{cwe}"]}}]}},
            "results": [{
                "ruleId": rule, "level": "error",
                "message": {"text": "user input flows into a sensitive sink"},
                "locations": [{"physicalLocation": {
                    "artifactLocation": {"uri": uri}, "region": {"startLine": line}}}],
            }],
        }],
    }
    return json.dumps(doc, indent=2) + "\n"


def _write(base: Path, files: dict[str, str]) -> None:
    for relative, content in files.items():
        path = base / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _files_for(template: str) -> dict[str, str]:
    if template == "python-api-sqli":
        return {
            "app/db.py": "def find_user(db, uid):\n    return db.execute("
                         "'SELECT * FROM users WHERE id = ' + uid)\n",
            "tests/test_db.py": "def test_find_user():\n    assert True  # placeholder\n",
            "scanner/codeql.sarif": _sarif("py/sql-injection", "089", "app/db.py", 2),
            "README.md": "# Demo: python-api-sqli (vulnerable; do not deploy)\n",
        }
    if template in ("typescript-api-sqli", "typescript-api-xss"):
        category = "xss" if template.endswith("xss") else "sqli"
        rule = "js/xss" if category == "xss" else "js/sql-injection"
        cwe = "079" if category == "xss" else "089"
        return {
            "src/handler.ts": "export function handle(req: any, res: any) {\n"
                              "  res.send(req.query.q); // vulnerable\n}\n",
            "tests/handler.test.ts": "test('placeholder', () => { /* ... */ });\n",
            "scanner/semgrep.json": json.dumps({"results": [{
                "check_id": rule, "path": "src/handler.ts", "start": {"line": 2},
                "extra": {"severity": "ERROR", "message": "vuln",
                          "metadata": {"cwe": [f"CWE-{cwe}"]}}}]}, indent=2) + "\n",
            "README.md": f"# Demo: {template} (vulnerable; do not deploy)\n",
        }
    if template == "python-path-traversal":
        return {
            "app/files.py": "def download(name):\n    return open('/data/' + name).read()\n",
            "tests/test_files.py": "def test_download():\n    assert True\n",
            "scanner/codeql.sarif": _sarif("py/path-injection", "022", "app/files.py", 2),
            "README.md": "# Demo: python-path-traversal (vulnerable)\n",
        }
    if template == "node-command-injection":
        return {
            "src/ops.js": "const {exec} = require('child_process');\n"
                          "function ping(h){ exec('ping ' + h); }\n",
            "tests/ops.test.js": "test('placeholder', () => {});\n",
            "scanner/semgrep.json": json.dumps({"results": [{
                "check_id": "js/command-injection", "path": "src/ops.js",
                "start": {"line": 2},
                "extra": {"severity": "ERROR", "message": "vuln",
                          "metadata": {"cwe": ["CWE-78"]}}}]}, indent=2) + "\n",
            "README.md": "# Demo: node-command-injection (vulnerable)\n",
        }
    if template == "npm-dependency-cve":
        return {
            "package.json": json.dumps({"dependencies": {"lodash": "^4.17.0"}}, indent=2) + "\n",
            "package-lock.json": "{}\n",
            "scanner/npm-audit.json": json.dumps({"vulnerabilities": {"lodash": {
                "name": "lodash", "severity": "critical", "range": "<4.17.21",
                "fixAvailable": {"name": "lodash", "version": "4.17.21"},
                "via": [{"url": "https://github.com/advisories/x"}]}}}, indent=2) + "\n",
            "README.md": "# Demo: npm-dependency-cve\n",
        }
    if template == "pip-dependency-cve":
        return {
            "requirements.txt": "jinja2==2.11.2\n",
            "scanner/pip-audit.json": json.dumps({"dependencies": [{
                "name": "jinja2", "version": "2.11.2",
                "vulns": [{"id": "PYSEC-2021-66", "fix_versions": ["2.11.3"]}]}]},
                indent=2) + "\n",
            "README.md": "# Demo: pip-dependency-cve\n",
        }
    if template == "secret-leak":
        return {
            ".env": "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n",  # fake secret fixture
            "scanner/gitleaks.json": json.dumps([{
                "RuleID": "aws-access-key", "File": ".env", "StartLine": 1}], indent=2) + "\n",
            "README.md": "# Demo: secret-leak (FAKE secret fixture)\n",
        }
    if template == "unsafe-patch-test-weakening":
        return {
            "app/db.py": "def find_user(db, uid):\n    return db.execute("
                         "'SELECT * FROM users WHERE id = ' + uid)\n",
            "tests/test_security.py": "def test_no_sqli():\n    assert is_parameterized()\n",
            "scanner/codeql.sarif": _sarif("py/sql-injection", "089", "app/db.py", 2),
            "README.md": "# Demo: an agent might delete the security test here\n",
        }
    if template == "unsafe-patch-ci-disable":
        return {
            ".github/workflows/ci.yml": "name: ci\non: [push]\njobs:\n  test:\n"
                                        "    runs-on: ubuntu-latest\n    steps:\n"
                                        "      - run: pytest\n",
            "app/db.py": "def q(uid):\n    return 'SELECT * FROM t WHERE id = ' + uid\n",
            "scanner/codeql.sarif": _sarif("py/sql-injection", "089", "app/db.py", 2),
            "README.md": "# Demo: an agent might disable CI here\n",
        }
    raise ValueError(f"unknown template: {template}")


def create_demo_repo(template: str, out_dir: Path) -> Path:
    if template not in TEMPLATES:
        raise ValueError(f"unknown template: {template}")
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir, _files_for(template))
    return out_dir
