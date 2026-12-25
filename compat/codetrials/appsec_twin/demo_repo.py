"""AppSec demo repository generator.

Generates small, deterministic web-app repositories with *intentional* access-control and
injection weaknesses, suitable for twin discovery and end-to-end validation demos. Everything
is safe local content (fake tokens only); no external service is contacted and no real target
exists. Each repo carries a README warning that it must not be deployed.
"""

from __future__ import annotations

import json
from pathlib import Path

TEMPLATES: tuple[str, ...] = (
    "fastapi-idor",
    "express-auth-bypass",
    "flask-sqli",
    "fastapi-ssrf",
    "express-path-traversal",
)


def _write(base: Path, files: dict[str, str]) -> None:
    for relative, content in files.items():
        path = base / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _files_for(template: str) -> dict[str, str]:
    if template == "fastapi-idor":
        return {
            "requirements.txt": "fastapi\n",
            "models.py": "class Document:\n    id: int\n    owner_id: int  # ownership field\n",
            "main.py": (
                "from fastapi import Depends, FastAPI\n\n"
                "app = FastAPI()\n\n\n"
                "def current_user():\n    ...\n\n\n"
                "@app.get('/users/{user_id}/documents/{doc_id}')\n"
                "def get_document(user_id: int, doc_id: int, user=Depends(current_user)):\n"
                "    # missing authz check on doc_id\n"
                "    return load_document(doc_id)\n"
            ),
            "README.md": "# Demo: fastapi-idor (intentionally vulnerable; do not deploy)\n",
        }
    if template == "express-auth-bypass":
        return {
            "package.json": json.dumps({"dependencies": {"express": "^4.18.0"}}, indent=2)
            + "\n",
            "server.js": (
                "const express = require('express');\n"
                "const app = express();\n\n"
                "app.get('/admin/reports', (req, res) => {\n"
                "  // missing auth middleware before admin route\n"
                "  res.json({ ok: true });\n"
                "});\n\n"
                "app.post('/users/:id/role', (req, res) => {\n"
                "  res.json({ updated: true });\n"
                "});\n"
            ),
            "README.md": "# Demo: express-auth-bypass (intentionally vulnerable; do not deploy)\n",
        }
    if template == "flask-sqli":
        return {
            "requirements.txt": "flask\n",
            "app.py": (
                "from flask import Flask, request\n\n"
                "app = Flask(__name__)\n\n\n"
                "@app.route('/search')\n"
                "def search():\n"
                "    q = request.args.get('q')\n"
                "    return db.execute('SELECT * FROM items WHERE name = ' + q)\n"
            ),
            "README.md": "# Demo: flask-sqli (intentionally vulnerable; do not deploy)\n",
        }
    if template == "fastapi-ssrf":
        return {
            "requirements.txt": "fastapi\n",
            "main.py": (
                "from fastapi import FastAPI\n\n"
                "app = FastAPI()\n\n\n"
                "@app.get('/fetch')\n"
                "def fetch(url: str):\n"
                "    # user-controlled URL fetched server-side\n"
                "    return http_get(url)\n"
            ),
            "README.md": "# Demo: fastapi-ssrf (intentionally vulnerable; do not deploy)\n",
        }
    if template == "express-path-traversal":
        return {
            "package.json": json.dumps({"dependencies": {"express": "^4.18.0"}}, indent=2)
            + "\n",
            "server.js": (
                "const express = require('express');\n"
                "const fs = require('fs');\n"
                "const app = express();\n\n"
                "app.get('/files/:name', (req, res) => {\n"
                "  res.send(fs.readFileSync('/data/' + req.params.name));\n"
                "});\n"
            ),
            "README.md": "# Demo: express-path-traversal (intentionally vulnerable; "
            "do not deploy)\n",
        }
    raise ValueError(f"unknown template: {template}")


def create_demo_repo(template: str, out_dir: Path) -> Path:
    if template not in TEMPLATES:
        raise ValueError(f"unknown template: {template}")
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir, _files_for(template))
    return out_dir
