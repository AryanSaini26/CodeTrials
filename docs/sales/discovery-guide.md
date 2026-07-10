# Launch Kit discovery guide

Use this guide to run a source-free discovery conversation. The goal is to learn enough to propose a
safe next step without asking for source code, prompts, logs, diffs, secrets, customer names, or
repo identifiers.

## Opening

Start with the operational problem:

> Teams are letting coding agents mutate real repositories. We help you see what happened, whether
> it was safe, and what evidence exists for security review.

Then ask which buyer lens matters most: AppSec, platform, developer productivity, AI governance, or
engineering leadership.

## Core questions

- Which coding agents or wrappers are in use?
- Do agents open PRs, run tests, call MCP tools, or interact with CI?
- Are any agents allowed to touch production-adjacent systems or credentials?
- How are risky changes reviewed today?
- What evidence would security, platform, or governance teams need before expanding usage?
- What would make a pilot successful, partial, or not worth continuing?

## Source-free data policy

Ask for categories, counts, and workflow descriptions. Do not ask for private source files, raw
prompts, terminal logs, diffs, secret values, repo URLs, email addresses, or customer identifiers.

## Suggested close

If the buyer is qualified, propose one of:

- a 20-minute feedback call;
- a design-partner pilot with source-free evidence;
- a paid AI Coding Agent Security Assessment;
- a narrower assessment-lite review if scope is uncertain.

If the buyer is not qualified, close honestly and offer to revisit when AI coding-agent usage is
active enough to evaluate.

