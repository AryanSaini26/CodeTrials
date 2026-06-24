# GitHub App

The CodeTrials GitHub App lets a repo or org adopt CodeTrials in the PR workflow:
it receives PR events, independently verifies the change, posts a comment, sets a
check status, and responds to `/codetrials` commands.

## Local development

```bash
codetrials github-app dev --webhook-secret dev-secret
# receiver on http://127.0.0.1:8767/webhook

codetrials github-app handle-event fixtures/pull_request.json
```

`handle-event` routes a saved webhook payload and prints the action CodeTrials
would take — handy for testing without a live GitHub connection.

## Events handled

| Event | Action |
|---|---|
| `pull_request.opened` / `synchronize` / `reopened` | Ingest + verify the PR |
| `check_suite.requested` | Verify the PR |
| `issue_comment.created` | Run a `/codetrials` command |

## Comment commands

```
/codetrials run
/codetrials run security
/codetrials run suite=auth agents=codex,claude attempts=3
/codetrials explain
/codetrials rerun failed
/codetrials approve
/codetrials reject
```

## Check statuses

| Verdict | Check conclusion |
|---|---|
| safe | `success` |
| warnings | `neutral` |
| blocked | `failure` |
| approval needed | `action_required` |

## Security

Every webhook is verified against `X-Hub-Signature-256` using the shared secret
(HMAC-SHA256, constant-time compare). Unsigned or mis-signed requests are
rejected with 401 before any processing.
