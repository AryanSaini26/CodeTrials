"""Refresh the single-file offline comparison viewer from checked-in evidence."""

import argparse
import base64
import json
from pathlib import Path

from codetrials.fixes.cli import _TEST
from codetrials.fixes.review import Comparison, report

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/compare"
PUBLIC = ROOT / "frontend/public"
HTML = PUBLIC / "compare/index.html"


def snapshot() -> str:
    retrieval = Comparison.model_validate_json((EXAMPLES / "retrieval.json").read_bytes())
    pytest = Comparison.model_validate_json((EXAMPLES / "exceptions.json").read_bytes())
    reports = {
        "retrieval": report(retrieval),
        "early": report(pytest),
        "late": report(pytest.model_copy(update={"as_of": "2026-12-26T05:25:21Z"})),
        "cart": json.loads((EXAMPLES / "cart-report.json").read_bytes()),
    }
    data = json.dumps({"reports": reports, "pytest": _TEST}, separators=(",", ":"))
    html = HTML.read_text(encoding="utf-8")
    start = '<script type="application/json" id="samples">'
    before, body = html.split(start)
    _, after = body.split("</script>", 1)
    html = before + start + data.replace("<", r"\u003c") + "</script>" + after
    font = base64.b64encode((PUBLIC / "agent-check/geist.woff2").read_bytes()).decode()
    license = (PUBLIC / "agent-check/OFL.txt").read_text(encoding="utf-8")
    first, rest = html.split("/* BUNDLED FONT */")
    _, last = rest.split("/* END FONT */")
    return (
        first
        + "/* BUNDLED FONT */\n"
        + "/* "
        + license
        + " */\n"
        + "@font-face{font-family:Geist;font-weight:100 900;font-display:swap;"
        + "src:url(data:font/woff2;base64,"
        + font
        + ") format('woff2')}\n"
        + "/* END FONT */"
        + last
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    built = snapshot()
    if parser.parse_args().check:
        if built != HTML.read_text(encoding="utf-8"):
            raise SystemExit("Run uv run python tools/sync_compare.py and commit the result")
    else:
        HTML.write_text(built, encoding="utf-8")
