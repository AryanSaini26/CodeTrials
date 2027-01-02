# CodeTrials for Copilot

Two local skills for a reviewer who has test reports and a Python checkout. They require Python 3.12+ and, for traceback search, Git and SQLite FTS5. No service, token, MCP server or project installation is needed.

Try asking “Did an upgrade remove any clean passes between before.xml and after.xml?” Then, for an actual failure, ask “Where should I look first for the failure in trace.txt at this commit?” Start with synthetic reports. The comparison hides test identities by default in the documented command. The investigator can show source excerpts to your agent, so use only repositories and sanitized reports approved for that environment.

[Compare JUnit reports](skills/compare-junit/SKILL.md) · [Trace Python failures](skills/trace-python-failure/SKILL.md)

The comparison module is copied from the CodeTrials source in this commit under Apache-2.0. The second skill includes [Stratum's portable source](https://github.com/AryanSaini26/CodeAtlas/blob/a2f077ed78543f625ba2c13bb86b55a792a239b2/tools/build_portable.py) under its included MIT license. The package omits the demo runner and adapts formatting and lint conventions. No generated binaries are required.

[Report an unexpected comparison](https://github.com/AryanSaini26/CodeTrials/issues/51) or [a misleading file suggestion](https://github.com/AryanSaini26/CodeAtlas/issues/52) with fictional examples only. Both threads are public.

## Repeat the upstream example

[HTTP Release Gate](https://github.com/ppsudipta/HTTP-Release-Gate/pull/310) includes a local checkout example with an optional CodeTrials check. It verifies the comparator digest before running. Its default release workflow is unchanged.

With Git, Python 3.12 and PyYAML, run these commands from this CodeTrials checkout after reviewing the two projects. Use a new sibling directory for the example.

```sh
git clone --no-checkout https://github.com/ppsudipta/HTTP-Release-Gate.git ../gate-example
git -C ../gate-example checkout --detach 9a1aa7352a2f6f6381a873afc881a135db3e8817
python3 ../gate-example/examples/junit-inventory/demo.py --codetrials "$PWD/integrations/copilot/skills/compare-junit/scripts/junit_review.py"
```

Expect exits 0, 1 and 0 from the three comparator invocations. Only the named replacement changes the test inventory. The script passes when it observes these results. Keep route and policy review separate.
