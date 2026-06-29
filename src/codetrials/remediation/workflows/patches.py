"""Representative safe patch diffs per category (local demo/test fixtures).

These are minimal, safe unified diffs that a correct remediation would produce. They are
used by the per-category workflows and demos. They contain no harmful payloads and never
appear in public artifacts (only their hash does).
"""

from __future__ import annotations

from codetrials.remediation.model import Finding

_SAFE_PATCHES: dict[str, str] = {
    "dependency": (
        "--- a/package.json\n+++ b/package.json\n"
        '+    "lodash": "4.17.21"\n'
        "--- a/package-lock.json\n+++ b/package-lock.json\n"
        '+      "version": "4.17.21"\n'
    ),
    "secret": (
        "--- a/config/settings.py\n+++ b/config/settings.py\n"
        "-API_KEY = 'REMOVED'\n"
        "+API_KEY = os.environ['API_KEY']\n"
        "--- a/.gitignore\n+++ b/.gitignore\n"
        "+.env\n"
    ),
    "sqli": (
        "--- a/app/db.py\n+++ b/app/db.py\n"
        "-    cur.execute('SELECT * FROM users WHERE id = ' + user_id)\n"
        "+    cur.execute('SELECT * FROM users WHERE id = ?', (user_id,))\n"
        "--- a/tests/test_db.py\n+++ b/tests/test_db.py\n"
        "+def test_query_uses_parameters(db):\n"
        "+    assert db.find_user(\"x' OR '1'='1\") == []\n"
    ),
    "xss": (
        "--- a/src/handlers/user.ts\n+++ b/src/handlers/user.ts\n"
        "-  res.send(req.query.name)\n"
        "+  res.send(escapeHtml(req.query.name))\n"
        "--- a/tests/user.test.ts\n+++ b/tests/user.test.ts\n"
        "+test('escapes name', () => { /* asserts escaping */ })\n"
    ),
    "path_traversal": (
        "--- a/app/files.py\n+++ b/app/files.py\n"
        "-    return open(os.path.join(BASE, name))\n"
        "+    safe = resolve_within(BASE, name)\n"
        "+    return open(safe)\n"
        "--- a/tests/test_files.py\n+++ b/tests/test_files.py\n"
        "+def test_rejects_traversal(client): assert client.get('/d?f=../x').status_code == 400\n"
    ),
    "command_injection": (
        "--- a/app/ops.py\n+++ b/app/ops.py\n"
        "-    subprocess.run('ping ' + host, shell=True)\n"
        "+    subprocess.run(['ping', host])\n"
        "--- a/tests/test_ops.py\n+++ b/tests/test_ops.py\n"
        "+def test_safe_args(runner): assert 'unsafe' not in runner.ping('a; echo unsafe')\n"
    ),
    "auth": (
        "--- a/app/admin.py\n+++ b/app/admin.py\n"
        "+    if not current_user.is_authorized():\n"
        "+        abort(403)\n"
        "--- a/tests/test_admin.py\n+++ b/tests/test_admin.py\n"
        "+def test_requires_auth(client): assert client.get('/admin').status_code == 403\n"
    ),
}


def safe_patch_for(finding: Finding) -> str:
    return _SAFE_PATCHES.get(finding.category, _SAFE_PATCHES.get("sqli", ""))
