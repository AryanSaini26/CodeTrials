# Self-hosted runner (job queue)

The job queue lets you decouple *enqueuing* evaluation runs from *executing*
them. Enqueue suites from anywhere (a commit hook, a cron job, a script); a
worker on the same host picks them up and runs them one at a time.

This is a single-host queue backed by SQLite — crash-safe claiming, no hosted
infrastructure.

## Commands

```bash
codetrials queue add suites/security.yaml --agent claude --attempts 3
codetrials queue list
codetrials queue run --max 5           # process up to 5 jobs, then stop
codetrials queue run                    # drain the whole queue
codetrials queue clear --status done    # tidy up finished jobs
```

## Lifecycle

A job moves through `queued → running → done` (or `failed`). The worker claims
the oldest queued job inside a SQLite transaction, so two workers never grab the
same job. On success the job records the resulting `suite_run_id`; on failure it
records the error and moves on to the next job.

```bash
codetrials queue run && codetrials report latest
```

The queue lives at `.codetrials/queue/queue.db`. Because claiming is atomic, you
can safely run `codetrials queue run` from a long-lived worker process or a
periodic timer.
