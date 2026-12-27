"""Plan, execute and reconcile trusted pytest batches on a specific Git revision."""

import argparse
import json
import subprocess
from pathlib import Path

from codetrials.job_evidence import Inventory, Matrix, Plan, Selection, parse, read_matrix, verify


def main(command: str, argv: list[str]) -> None:
    parser = argparse.ArgumentParser(prog=f"codetrials {command}", description=__doc__)
    if command != "run-job":
        parser.add_argument("--commit", required=True, help="Full reviewed Git commit")
    if command == "plan-jobs":
        parser.add_argument("selection", type=Path, help="Stratum test-plan manifest")
        parser.add_argument("collection", type=Path, help="Inventory produced by collect-tests")
        parser.add_argument("--run", required=True, help="Unique CI run identifier")
        parser.add_argument("--configuration", required=True, help="CI matrix configuration label")
        parser.add_argument("--shards", type=int, default=1)
        parser.add_argument("--attempts", type=int, default=1)
    elif command == "run-job":
        parser.add_argument("expected", type=Path)
        parser.add_argument("job", help="Batch-shard-attempt key from expected jobs")
        parser.add_argument(
            "--out", type=Path, required=True, help="Directory outside the checkout"
        )
    elif command == "verify-jobs":
        parser.add_argument("expected", type=Path)
        parser.add_argument("receipts", type=Path, nargs="*")
    args = parser.parse_args(argv)
    try:
        if command == "plan-jobs":
            plan = Plan(
                selection=parse(Selection, args.selection.read_bytes()),
                inventory=parse(Inventory, args.collection.read_bytes()),
                run=args.run,
                configuration=args.configuration,
                shards=args.shards,
                attempts=args.attempts,
            )
            if args.commit != plan.selection.head:
                raise ValueError("Stratum plan does not target the reviewed commit")
            matrix = Matrix(plan=plan, jobs=plan.jobs())
            print(matrix.model_dump_json(by_alias=True, indent=2))
        elif command == "verify-jobs":
            matrix, expected_hash = read_matrix(args.expected, args.commit)
            report = verify(matrix, expected_hash, args.receipts)
            print(json.dumps(report, indent=2))
            raise SystemExit({"passed": 0, "not_clean": 1, "invalid": 2}[str(report["status"])])
        else:
            from codetrials.job_runner import collect, run_job

            if command == "collect-tests":
                print(collect(args.commit).model_dump_json(indent=2))
            else:
                matrix, expected_hash = read_matrix(args.expected)
                raise SystemExit(run_job(matrix, expected_hash, args.job, args.out))
    except ModuleNotFoundError as exc:
        parser.error(f"Install pytest and project dependencies in this Python environment. {exc}")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        if command == "verify-jobs":
            print(json.dumps({"status": "invalid", "problems": [str(exc)]}, indent=2))
            raise SystemExit(2) from exc
        parser.error(str(exc))
