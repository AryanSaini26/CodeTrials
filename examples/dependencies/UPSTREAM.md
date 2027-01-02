# Two upstream checks for maintainers

These replays run in CodeTrials CI. Neither requires upstream permissions, private logs or changes to anyone else's test jobs. [Workflow](../../.github/workflows/upstream-replays.yml)

## Did changing Starlette alter FastAPI's behavior?

[FastAPI PR 17121](https://github.com/fastapi/fastapi/pull/17121) changes the Starlette pin from 1.7.0 to 1.11.2. In a disposable Linux environment with Git, Python 3.12 and uv 0.13.15, run `bash examples/dependencies/fastapi.sh`. The script checks the diff, exports version constraints from both pinned lockfiles and creates separate environments. It stops if other installed versions change.

The selected tests cover path and query parameters, forms, body parsing, encoding, response models and schemas. CodeTrials requires identical test identities, no lost passes and clean outcomes. A matching sample says nothing about untested behavior. The workflow does not post comments or make a merge decision.

## Can the terminal disagree with the report?

In [this two-worker run](https://github.com/AryanSaini26/CodeTrials/actions/runs/53309402363), rpytest reported a missing outcome even though the XML matched serial pytest. The console job runs two public examples under pytest 8.4.2 and prints the lines around each node ID. Both tests pass. With capture disabled during a print, the outcome moves to the next line. A parser expecting a single line can miss it.

The [separate control](https://github.com/AryanSaini26/CodeTrials/actions/runs/53309815781) expects that specific error at the pinned rpytest commit, 290 matching XML outcomes and a CodeTrials review verdict. Preserve runner failures in real jobs. [Include the process outcomes](../../action/junit/#what-if-the-process-failed-but-the-xml-looks-clean) and [report mismatches using public counts only](https://github.com/AryanSaini26/CodeTrials/issues/new?template=junit-pilot.md).
