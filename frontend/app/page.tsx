import { Activity, Eye, FileWarning, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { ConsoleCard } from "@/components/console-card";
import { EvidenceChain } from "@/components/evidence-chain";
import { PrivacyBoundaryCard } from "@/components/privacy-boundary-card";
import { ProductConsolePreview } from "@/components/product-console-preview";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { sampleReports } from "@/lib/data/demo";

const PROBLEMS = [
  {
    icon: Eye,
    title: "Unobserved agents",
    body: "Agents create PRs, call tools, and run commands, but traditional logs rarely explain agent context, intent, or causal chains.",
  },
  {
    icon: Activity,
    title: "Risky MCP and tool access",
    body: "Agents can touch GitHub, CI, network, shell, filesystem, and secrets-adjacent workflows through tools and MCP servers.",
  },
  {
    icon: FileWarning,
    title: "No evidence for security reviews",
    body: "Security teams need proof of what agents did, what was rejected, what controls exist, and what gaps remain.",
  },
];

const STEPS = [
  {
    n: "01",
    title: "Connect",
    body: "GitHub, MCP, CI, and local agent sessions.",
  },
  {
    n: "02",
    title: "Observe and detect",
    body: "Source-free telemetry feeds Gateway, ADR, Red Team, and Trust Center.",
  },
  {
    n: "03",
    title: "Prove",
    body: "Generate incidents, trust evidence, reports, remediation summaries, and signed proofs.",
  },
];

const AUDIENCES = [
  {
    title: "Security engineers",
    body: "Rolling out AI coding agents who need visibility and evidence, not vendor success messages.",
  },
  {
    title: "Platform teams",
    body: "Integrating agents with GitHub, MCP, and CI who need guardrails and a source-free audit trail.",
  },
  {
    title: "Security reviewers & buyers",
    body: "Who need signed, source-free proof of what agents did — verifiable offline.",
  },
];

const FAQ = [
  {
    q: "Do you store our source code or prompts?",
    a: "No. CodeTrials is source-free by construction. It stores and shows only categories, buckets, hashes, reason codes, and signatures — never source code, prompts, diffs, logs, repo names, URLs, or secrets.",
  },
  {
    q: "Does it block or kill agent actions?",
    a: "It is observe-first. In this demo nothing is auto-blocked, killed, or quarantined — decisions are recorded as categories (e.g. approval_required).",
  },
  {
    q: "How is the evidence trustworthy?",
    a: "Every run produces an HMAC-signed proof binding the telemetry schema, event store, incident, and trust evidence. Anyone can re-verify it offline; tampering invalidates it.",
  },
  {
    q: "Is this data real?",
    a: "No. Everything shown here is labeled local_demo or sample. There are no customer, revenue, production, or compliance claims.",
  },
];

function Section({
  id,
  eyebrow,
  title,
  children,
}: {
  id?: string;
  eyebrow?: string;
  title?: string;
  children: React.ReactNode;
}) {
  return (
    <section id={id} className="border-b border-border/50 py-16">
      <div className="mx-auto max-w-content px-5">
        {eyebrow ? (
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">
            {eyebrow}
          </p>
        ) : null}
        {title ? <h2 className="mb-8 max-w-2xl text-balance">{title}</h2> : null}
        {children}
      </div>
    </section>
  );
}

export default function Home() {
  return (
    <>
      <SiteHeader active="/" />
      <main>
        {/* Hero */}
        <section className="border-b border-border/50 pb-14 pt-16">
          <div className="mx-auto grid max-w-content items-center gap-10 px-5 md:grid-cols-[1.05fr_.95fr]">
            <div className="animate-fade-up">
              <span className="mb-4 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
                <ShieldCheck className="h-3.5 w-3.5 text-cyan" /> Source-free agent security
              </span>
              <h1 className="text-balance">Security and trust evidence for AI coding agents.</h1>
              <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
                CodeTrials connects to GitHub, MCP, CI, and agent workflows to capture source-free
                telemetry, detect risky behavior, validate controls, and generate signed trust
                evidence — without storing source code, prompts, raw logs, diffs, repo names, URLs,
                or secrets.
              </p>
              <div className="mt-6 flex flex-wrap gap-3">
                <Button href="/docs/start-here" size="lg">
                  Request assessment call
                </Button>
                <Button href="/demo" size="lg" variant="ghost">
                  View interactive demo
                </Button>
                <a href="/compare/index.html" className="self-center text-sm font-medium text-cyan underline underline-offset-4">
                  Compare two fixes
                </a>
                <a href="/agent-check/index.html" className="self-center text-sm font-medium text-cyan underline underline-offset-4">
                  Check an MCP request
                </a>
              </div>
              <p className="mt-6 font-mono text-[13px] text-cyan">
                Agent → Tool → Permission → Decision → Incident → Trust Gap → Proof
              </p>
            </div>
            <div className="animate-fade-up">
              <ConsoleCard />
            </div>
          </div>
        </section>

        {/* Problem */}
        <Section
          eyebrow="The problem"
          title="AI coding agents now touch your engineering workflow. Security can't see enough."
        >
          <div className="grid gap-4 md:grid-cols-3">
            {PROBLEMS.map((p) => (
              <Card key={p.title}>
                <CardHeader>
                  <CardTitle>{p.title}</CardTitle>
                  <p.icon className="h-5 w-5 text-cyan" aria-hidden />
                </CardHeader>
                <CardBody>{p.body}</CardBody>
              </Card>
            ))}
          </div>
        </Section>

        {/* How it works */}
        <Section eyebrow="How it works" title="Connect, observe and detect, prove.">
          <div className="grid gap-4 md:grid-cols-3">
            {STEPS.map((s) => (
              <Card key={s.n} elevated>
                <div className="mb-2 font-mono text-2xl font-bold text-cyan">{s.n}</div>
                <CardTitle>{s.title}</CardTitle>
                <CardBody className="mt-1.5">{s.body}</CardBody>
              </Card>
            ))}
          </div>
        </Section>

        {/* Threat demo + Evidence Graph preview */}
        <Section
          eyebrow="Interactive threat demo"
          title="Follow one risky AI-agent session from tool call to signed proof."
        >
          <div className="rounded-2xl border border-border bg-panel p-5">
            <EvidenceChain />
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <Button href="/demo">Open the threat demo</Button>
              <span className="text-sm text-ink-muted">
                Every step shows what was captured and what CodeTrials refused to store.
              </span>
            </div>
          </div>
        </Section>

        {/* Product console preview */}
        <Section eyebrow="Product console" title="One console for setup, sessions, incidents, trust, and evidence.">
          <ProductConsolePreview />
        </Section>

        {/* Sample reports */}
        <Section eyebrow="Sample reports" title="Deliverables security teams can actually use.">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {sampleReports.map((r) => (
              <Card key={r.key}>
                <CardHeader>
                  <CardTitle>{r.title}</CardTitle>
                  <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[10px] uppercase text-ink-muted">
                    {r.label}
                  </span>
                </CardHeader>
                <CardBody>{r.proves}</CardBody>
              </Card>
            ))}
          </div>
          <div className="mt-5">
            <Link href="/reports" className="text-cyan hover:underline">
              Browse the reports gallery →
            </Link>
          </div>
        </Section>

        {/* Privacy & proof model */}
        <Section eyebrow="Privacy & proof" title="Source-free by construction. Signed by default.">
          <PrivacyBoundaryCard />
        </Section>

        {/* Who it's for */}
        <Section eyebrow="Who it's for">
          <div className="grid gap-4 md:grid-cols-3">
            {AUDIENCES.map((a) => (
              <Card key={a.title}>
                <CardTitle>{a.title}</CardTitle>
                <CardBody className="mt-1.5">{a.body}</CardBody>
              </Card>
            ))}
          </div>
        </Section>

        {/* CTA */}
        <Section>
          <div className="flex flex-col items-start gap-4 rounded-2xl border border-cyan/30 bg-panel-elevated p-7 md:flex-row md:items-center">
            <div>
              <h2 className="mb-1 text-2xl">Run a local, source-free assessment.</h2>
              <p className="max-w-xl">
                See exactly what an AI coding agent did — which tools, permissions, and data labels
                were involved — with a signed proof and zero private data.
              </p>
            </div>
            <div className="flex gap-3 md:ml-auto">
              <Button href="/docs/start-here" size="lg">
                Request assessment call
              </Button>
              <Button href="/demo" size="lg" variant="ghost">
                View demo
              </Button>
            </div>
          </div>
        </Section>

        {/* FAQ */}
        <Section eyebrow="FAQ" title="Common questions.">
          <div className="grid gap-4 md:grid-cols-2">
            {FAQ.map((item) => (
              <Card key={item.q}>
                <CardTitle>{item.q}</CardTitle>
                <CardBody className="mt-1.5">{item.a}</CardBody>
              </Card>
            ))}
          </div>
        </Section>
      </main>
      <SiteFooter />
    </>
  );
}
