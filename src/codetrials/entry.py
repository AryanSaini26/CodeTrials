"""Dispatch common paths without constructing the entire Typer command catalog."""

import sys

HELP = """Usage: codetrials COMMAND [OPTIONS]

Evaluate a patch or compare two sets of outcomes.

  audit-tests OLD NEW CONTROL TEST Trace a trusted Python regression test
  audit-harness REPORT CONTROLS     Check paired SWE-bench evidence offline
  review-junit BASE.xml NEW.xml    Compare JUnit failures, test IDs and retries
  review-pair BASE.json NEW.json   Show gains, losses and missing evidence
  review-patch CHANGE.patch        Explain Java review signals
  validate SUITE.yaml              Check a suite without running it
  run SUITE.yaml                   Run repository checks in worktrees
  compare latest                   Compare attempts from the last run
  timeline latest                  Inspect the execution trace
  export latest --static-site DIR  Write a local report

  report RUN                      Rebuild a report
  show RUN                        Inspect a stored attempt
  rerun RUN                       Repeat a recorded run
  replay RUN                      Replay trace events
  differential RUN                Review behavioral changes

Use COMMAND --help for details.
"""


def main() -> None:
    args = sys.argv[1:]
    if not args or args in (["-h"], ["--help"]):
        print(HELP, end="")
        return
    if args[0] == "audit-tests":
        from codetrials.oracle.audit import main as assess

        assess(args[1:])
        return
    if args[0] == "audit-harness":
        from codetrials.harness import main as audit

        audit(args[1:])
        return
    if args[0] == "review-junit":
        from codetrials.junit_review import main as junit

        junit(args[1:])
        return
    if args[0] == "review-pair":
        from codetrials.paired_review import main as pair

        pair(args[1:])
        return
    if args and args[0] == "review-patch":
        from codetrials.triage import main as patch

        patch(args[1:])
        return
    if args and not args[0].startswith("-"):
        import typer

        from codetrials.suite_cli import register

        suites = typer.Typer(name="codetrials")
        register(suites)
        if any(command.name == args[0] for command in suites.registered_commands):
            suites()
            return
    print("Unknown command. Run codetrials --help for installed commands.", file=sys.stderr)
    raise SystemExit(2)


if __name__ == "__main__":
    main()
