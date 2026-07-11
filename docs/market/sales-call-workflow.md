# Sales Call Workflow

CodeTrials uses this workflow to keep discovery calls structured, narrow, and source-free.

The sales-call workflow helps a founder run a structured source-free discovery or demo call.

Commands:

```bash
codetrials market sales-call plan --persona appsec --out discovery-call-plan.md
codetrials market sales-call notes-template --out call-notes-template.md
codetrials market sales-call score-notes call-notes.json --out call-score.json
```

## Call shape

1. Confirm persona, rollout stage, and current AI coding-agent usage.
2. Ask how GitHub, MCP, CI, credentials, and local agents are governed.
3. Identify security review urgency and pilot blockers.
4. Show local_demo/sample reports and proof concepts.
5. Agree on a next step: sample report review, discovery follow-up, or pilot scoping.

## Notes boundary

Use category-only notes. If private call notes exist elsewhere, keep them out of public launch
artifacts and refer to them only by digest or local private reference.
