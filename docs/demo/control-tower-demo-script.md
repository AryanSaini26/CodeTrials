# Control Tower — demo script (v3.8)

A five-minute, source-free walkthrough of continuous agentic exposure management. Every command runs
locally against bundled `local_demo` fixtures and makes no external calls.

## 0. Framing (30s)

> "Splunk and Datadog ingest raw telemetry. Jira and PagerDuty route tickets and pages. Neither
> answers, for AI coding agents: **what changed in our risk posture since last week, what got worse,
> what controls failed, and can we prove it?** CodeTrials' Control Tower is that source-free
> continuous evidence layer. Monitoring is local; it never runs a daemon, opens a ticket, or sends an
> event."

## 1. Run the loop once (1m30s)

```bash
codetrials control-tower init
codetrials control-tower run once
```

This snapshots posture across every CodeTrials system, then computes drift, control validation,
policy SLOs, and triage — all source-free, all local. No background daemon is started.

## 2. What changed (1m)

```bash
codetrials control-tower drift explain .codetrials/control-tower/latest/risk-drift.json
codetrials control-tower slo evaluate
codetrials control-tower triage prioritize
```

> "Here's what got worse this week — as drift categories and severity buckets — which policy SLOs
> breached, and what to fix first, prioritized by bucket, never fake precision."

## 3. Mobilize and preview — all dry-run (45s)

```bash
codetrials control-tower remediation mobilize
codetrials control-tower alerts preview --profile security-team
codetrials control-tower tickets preview --profile engineering
codetrials control-tower alerts export --profile slack --dry-run
```

> "The mobilization plan maps risk to owner categories. The alert/ticket previews carry categories
> and buckets only — no destinations or webhook URLs — and export is dry-run and confirm-gated. It
> never calls Slack or opens a Jira ticket."

## 4. Digest and prove (1m)

```bash
codetrials control-tower digest weekly --out weekly-agentic-risk-digest.html
codetrials control-tower evidence build
codetrials control-tower proof latest
codetrials control-tower proof verify .codetrials/control-tower/latest/control-tower-proof.json
```

> "The weekly digest is executive-readable with no fabricated production, revenue, or customer
> claims. The signed proof attests the recorded posture over time — not global runtime safety."

## 5. It's source-free (15s)

```bash
codetrials control-tower demo-pack --out control-tower-demo/
codetrials control-tower privacy-check control-tower-demo/
codetrials control-tower-benchmark run all
```

The privacy check reports violation categories only (zero here); the benchmark proves the outcomes
deterministically. Nowhere is a real destination, webhook, name, repo, token, prompt, or diff stored.
