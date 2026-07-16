# CodeTrials Commercial Proof Release — the plan

The platform is technically complete through v4.2. The largest remaining risk is no longer technical
feasibility; it is commercial: **will a real company pay?** This release does not expand the product.
It compresses the broad platform into one focused, sellable offer and generates the source-free
go-to-market assets needed to run a Commercial Proof Program.

> **Objective:** turn CodeTrials from a technically complete platform into a paid, externally
> validated business by securing one agent vendor, one enterprise relying party, and one paid
> bilateral pilot.

## Positioning

CodeTrials verifies AI coding agents before enterprises let them access repositories, MCP tools, CI,
and internal developer systems.

### The three-product ladder

| Product | Buyer outcome |
| --- | --- |
| Assessment | Understand current AI-agent security risk |
| Continuous Assurance | Continuously prove the agreed security objectives are being met |
| Trust Exchange | Admit or reject agents by identity, authority, and current security posture |

Lead with one clear outcome, one wedge (external coding agent → enterprise GitHub), and one signed
decision a buyer can audit. Do not lead with every module, command, dashboard, SDK, benchmark,
framework mapping, or the whole changelog.

## The first wedge

An external coding agent requesting enterprise GitHub access. Before access is granted, CodeTrials
verifies identity, delegated authority, requested capability, MCP/tool posture, change-assurance
posture, evidence freshness, continuous-assurance contract status, and the relying-party policy —
then issues a signed decision:

- Read repository metadata → `allow`
- Post a pull-request review → `require_approval`
- Modify a GitHub Actions workflow → `deny`
- Use an expired Assurance Passport → `insufficient_evidence`

## The paid bilateral pilot

The **CodeTrials External Agent Trust Pilot**: one agent vendor, one enterprise team, one to five
repositories, GitHub as the primary protected surface, four to six weeks, **paid**. A reduced
design-partner price is reasonable, but it should still be paid — a free pilot produces low urgency
and no proof of willingness to pay. See
[the pilot scope](../sales/external-agent-trust-pilot-scope.md).

## Pricing (hypotheses only)

Every figure is a planning hypothesis, never a quote or achieved revenue. See
[the pricing hypotheses](../sales/agent-trust-pricing-hypotheses.md). A price is a hypothesis until a
real buyer pays.

## Decision gates

1. **Before finishing v4.2 expansion** — one vendor agrees the passport solves a real problem; one
   enterprise agrees the admission policy is valuable.
2. **Before full federation** — one bilateral integration; one paid pilot.
3. **Before hosted SaaS** — three customers ask for hosted operation and will pay enough to fund it.
4. **Before a public trust registry** — at least five active issuers, five relying parties, a real
   governance requirement.
5. **Before hiring significantly** — a repeatable paid-pilot motion, at least two annual
   conversions, a clear buyer and budget owner.

## The twelve execution trials

Trials 1–8 produce generated, source-free artifacts (available via `codetrials commercial`): the
demo scripts, a sample Assurance Passport and admission receipt, the pilot scope, buyer and vendor
explainers, and target-list templates. Trials 9–12 are **human field work** this release prepares
for but cannot perform: running vendor and buyer calls, securing a design-partner pairing, and
closing the first paid pilot. That first paid pilot — and the first annual conversion after it —
matters more than another year of features.

## What this release deliberately does not do

It does not fabricate customers, logo claims, testimonials, production usage, revenue, savings,
incident-prevention, or compliance/certification. It does not build a global issuer registry,
multi-cloud deployment, full SPIFFE federation, a public certificate authority, a billing platform,
or a hosted SaaS — those require customer evidence first. Generate the assets with `codetrials
commercial pack` and verify honesty with `codetrials commercial readiness`.
