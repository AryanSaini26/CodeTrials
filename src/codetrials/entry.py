"""Dispatch common paths without constructing the entire Typer command catalog."""

import sys

HELP = """Usage: codetrials COMMAND [OPTIONS]

Evaluate a patch or compare two sets of outcomes.

  review-pair BASE.json NEW.json   Show gains, losses and missing evidence
  review-patch CHANGE.patch        Explain Java review signals
  validate SUITE.yaml              Check a suite without running it
  run SUITE.yaml                   Run repository checks in worktrees
  compare latest                   Compare attempts from the last run
  timeline latest                  Inspect the execution trace
  export latest --static-site DIR  Write a local report

Use COMMAND --help for details or --all for the full command catalog.
"""


def main() -> None:
    args = sys.argv[1:]
    if not args or args in (["-h"], ["--help"]):
        print(HELP, end="")
        return
    if args and args[0] == "review-pair":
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
    from codetrials.cli import app

    app(args=["--help"] if args == ["--all"] else args)


if __name__ == "__main__":
    main()
