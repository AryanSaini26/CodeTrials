"""Dispatch common paths without constructing the entire Typer command catalog."""

import sys

HELP = """Usage: codetrials COMMAND [OPTIONS]

Evaluate a patch or compare two sets of outcomes.

  replay-pair PLAN --repo DIR      Check one obligation on base, A, B and both
  review-rule REPORT              Transfer a reviewed rule to another operation
  rule-siblings FILE OPERATION    Find similar Python operations without importing them
  decision-trace CASE             Verify user decisions and committed effects
  compare-fixes CASE               Contrast candidate behavior and prior reviews
  agent-check CASE --old A --new B Compare tool requests through two Python adapters
  rollback CASE --old A --new B    Check saved work across two Python releases
  collect-tests --commit HEAD      Collect pytest IDs on a clean checkout
  plan-jobs PLAN COLLECTION        Freeze early and full test partitions
  run-job EXPECTED JOB             Record a trusted pytest job and receipt
  verify-jobs EXPECTED RECEIPTS    Check artifacts against the reviewed commit
  compare-jobs BASE_DIR HEAD_DIR   Identify new failures and shortlist misses
  compare-selectors BASE OLD NEW   Compare two shortlists on the same patch
  order-new PLAN BASE HEAD         Put newly collected pytest IDs first
  review-window PLAN OBSERVATIONS Check paired test outcomes in revision order
  freeze-rollout CHANGES.csv       Pin a planned selector comparison before jobs run
  review-rollout MANIFEST          Check selector recall across groups of patches
  audit-tests OLD NEW CONTROL TEST Trace a trusted Python regression test
  audit-harness REPORT CONTROLS     Check paired SWE-bench evidence offline
  check-release [SAMPLES]         Check MCP replies and tool catalogs both ways
  recover-tests HEAD BASE OLD NEW  Find earlier tests that uncover lost behavior
  crossover AA AB BA BB           Check upgrade and rollback on fixed suites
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
    if args[0] == "check-release":
        from codetrials.release.cli import main as check_release

        raise SystemExit(check_release(args[1:]))
    if args[0] == "recover-tests":
        from codetrials.recover_tests import main as recover_tests

        recover_tests(args[1:])
        return
    if args[0] == "replay-pair":
        from codetrials.pair.cli import main as replay_pair

        replay_pair(args[1:])
        return
    if args[0] == "review-rule":
        from codetrials.rules.cli import main as review_rule

        review_rule(args[1:])
        return
    if args[0] == "rule-siblings":
        from codetrials.rules.siblings import main as rule_siblings

        rule_siblings(args[1:])
        return
    if args[0] == "decision-trace":
        from codetrials.decision_trace import main as decision_trace

        decision_trace(args[1:])
        return
    if args[0] == "compare-fixes":
        from codetrials.fixes.cli import main as compare_fixes

        compare_fixes(args[1:])
        return
    if args[0] == "agent-check":
        from codetrials.agent_check.cli import main as agent_check

        agent_check(args[1:])
        return
    if args[0] == "rollback":
        from codetrials.rollback.cli import main as rollback

        rollback(args[1:])
        return
    if args[0] in ("collect-tests", "plan-jobs", "run-job", "verify-jobs"):
        from codetrials.jobs_cli import main as jobs

        jobs(args[0], args[1:])
        return
    if args[0] == "compare-jobs":
        from codetrials.job_comparison import main as compare_jobs

        compare_jobs(args[1:])
        return
    if args[0] == "compare-selectors":
        from codetrials.selector_review import main as review_selectors

        review_selectors(args[1:])
        return
    if args[0] == "order-new":
        from codetrials.new_first import main as order_new

        order_new(args[1:])
        return
    if args[0] == "review-window":
        from codetrials.window_review import main as window_review

        window_review(args[1:])
        return
    if args[0] == "freeze-rollout":
        from codetrials.rollout import freeze_main

        freeze_main(args[1:])
        return
    if args[0] == "review-rollout":
        from codetrials.rollout import main as review_rollout

        review_rollout(args[1:])
        return
    if args[0] == "audit-tests":
        from codetrials.oracle.audit import main as assess

        assess(args[1:])
        return
    if args[0] == "audit-harness":
        from codetrials.harness import main as audit

        audit(args[1:])
        return
    if args[0] == "crossover":
        from codetrials.crossover import main as crossover

        crossover(args[1:])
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
