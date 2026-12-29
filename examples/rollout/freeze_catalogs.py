"""Derive closed ListToolsResult schema subsets from the two official downloads."""

import hashlib
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "src/codetrials/release"
VERSIONS = ("2025-11-25", "2026-07-28")


def extract(version, path):
    raw = path.read_bytes()
    source = json.loads(raw)
    definitions = {}

    def walk(value):
        if isinstance(value, list):
            return [walk(child) for child in value]
        if not isinstance(value, dict):
            return value
        if "$ref" in value:
            prefix, name = value["$ref"].rsplit("/", 1)
            if prefix != "#/$defs":
                raise ValueError("Non-local protocol reference")
            if name not in definitions:
                definitions[name] = {}
                definitions[name] = walk(source["$defs"][name])
        return {
            k: walk(v) for k, v in value.items() if k != "description" or not isinstance(v, str)
        }

    slim = {
        "$schema": source["$schema"],
        **walk({"$ref": "#/$defs/ListToolsResult"}),
        "$defs": definitions,
        "$comment": (
            f"Derived from modelcontextprotocol/modelcontextprotocol schema/{version}/schema.json. "
            "Only ListToolsResult and dependencies retained. Documentation stripped. "
            f"See MCP-LICENSE.txt. Original SHA256 {hashlib.sha256(raw).hexdigest()}"
        ),
    }
    (OUT / f"{version}.json").write_text(json.dumps(slim, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    for release in VERSIONS:
        extract(release, Path(sys.argv[1]) / f"{release}.json")
