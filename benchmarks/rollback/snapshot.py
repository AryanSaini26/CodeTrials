"""Refresh public samples from explicit synthetic inputs. Never accepts private adapters."""

import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path

from codetrials.rollback.check import Case, run
from codetrials.rollback.protocol import Environment

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "examples/rollback"
WEB = ROOT / "frontend/public/rollback"
SAMPLES = {
    "lost": ("priority", "old_job", "new_job", "failed"),
    "kept": ("priority", "preserving_job", "new_job", "passed"),
    "extra": ("plan", "plan_reader", "proposed_plan", "failed"),
    "strict": ("plan", "plan_reader", "plan_reader", "passed"),
    "dropped": ("ticket", "ticket", "broken_ticket", "inconclusive"),
    "routed": ("ticket", "ticket", "ticket", "passed"),
}


def verify_archive(name, adapter, stem):
    result = json.loads(Path(__file__).with_name(f"{name}.json").read_text())
    assert result["status"] == "passed" and len(result["routes"]) == 6
    assert all(row["status"] == "passed" for row in result["routes"])
    for side in ("old", "new"):
        info = result["environments"][side]
        pins = (DIR / f"{stem}{side}.txt").read_bytes()
        assert info["pins_sha256"] == hashlib.sha256(pins).hexdigest()
        assert info["pins"] == len(pins.splitlines())
        code = (DIR / adapter).read_bytes()
        assert info["adapter_sha256"] == hashlib.sha256(code).hexdigest()
    return result


async def main(write):
    records = {}

    def local(name):
        return Environment(Path(sys.executable), DIR / f"{name}.py")

    for name, (case, old, new, expected) in SAMPLES.items():
        data = Case.model_validate_json((DIR / f"{case}.json").read_bytes())
        result = await run(data, local(old), local(new), 10, 40)
        report = result.observation.report()
        assert report["status"] == expected, name
        records[name] = {"status": expected, "routes": report["routes"]}
        if name == "lost":
            assert result.witness.input == {"ticket": 7, "priority": "urgent"}
        if name == "extra":
            assert result.witness.input == data.input
    verify_archive("prefect", "prefect_record.py", "prefect-")
    sdk = verify_archive("pydantic-ai", "conversation.py", "")
    records["sdk"] = {"status": sdk["status"], "routes": sdk["routes"]}
    output = "export const records = " + json.dumps(records, indent=2) + ";\n"
    target = WEB / "records.mjs"
    if write:
        target.write_text(output)
    else:
        assert target.read_text() == output, "Stale demonstration. Review before refreshing."
    print("Checked six controlled traces and two archived SDK results.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    asyncio.run(main(parser.parse_args().write))
