import Link from "next/link";
import { EvidenceChain } from "@/components/evidence-chain";
import { PrivacyBoundaryCard } from "@/components/privacy-boundary-card";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { StatusPill } from "@/components/badges";
import { Card, CardBody, CardTitle } from "@/components/ui/card";

export const metadata = {
  title: "Start here — CodeTrials",
  description: "A technical evaluator's entrypoint: what CodeTrials is, the 60-second demo, the " +
    "local demo path, and the security, privacy, and proof model.",
};

const SECTIONS = [
  { id: "what", label: "What is CodeTrials?" },
  { id: "demo", label: "60-second demo" },
  { id: "local", label: "Local demo path" },
  { id: "privacy", label: "Security & privacy model" },
  { id: "proof", label: "Proof model" },
  { id: "assessment", label: "Assessment workflow" },
  { id: "reports", label: "Sample reports" },
  { id: "setup", label: "Developer setup" },
];

function Anchor({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-20 border-t border-border/60 py-8">
      <h2 className="mb-3 text-2xl">{title}</h2>
      <div className="max-w-3xl text-ink-secondary">{children}</div>
    </section>
  );
}

export default function StartHerePage() {
  return (
    <>
      <SiteHeader active="/docs/start-here" />
      <main className="mx-auto max-w-content px-5 py-10">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">
          Docs · start here
        </p>
        <h1 className="mt-2 max-w-2xl text-balance text-4xl font-bold">
          A technical evaluator&apos;s entrypoint.
        </h1>
        <p className="mt-3 max-w-2xl text-ink-secondary">
          Everything you need to understand CodeTrials in a few minutes — and run a local,
          source-free assessment yourself.
        </p>

        <nav className="mt-6 flex flex-wrap gap-2">
          {SECTIONS.map((s) => (
            <a
              key={s.id}
              href={`#${s.id}`}
              className="rounded-full border border-border bg-panel px-3 py-1 text-sm text-ink-secondary hover:text-ink"
            >
              {s.label}
            </a>
          ))}
        </nav>

        <Anchor id="what" title="What is CodeTrials?">
          <p>
            CodeTrials captures source-free telemetry from AI coding agents across GitHub, MCP, CI,
            and agent workflows, detects risky behavior, validates controls, and generates signed
            trust evidence — without storing source code, prompts, raw logs, diffs, repo names, URLs,
            or secrets. The frontend you are viewing is the product layer over that backend.
          </p>
        </Anchor>

        <Anchor id="demo" title="60-second demo">
          <p className="mb-4">
            Follow one risky agent session from tool call to signed proof. This is the CodeTrials
            Evidence Graph:
          </p>
          <EvidenceChain />
          <p className="mt-4">
            <Link href="/demo" className="text-cyan hover:underline">
              Open the interactive threat demo →
            </Link>
          </p>
        </Anchor>

        <Anchor id="local" title="Local demo path">
          <p className="mb-3">
            The backend is local-first and offline. Generate and verify a full source-free demo:
          </p>
          <pre className="overflow-x-auto rounded-xl border border-border bg-bg-secondary p-4 font-mono text-[13px] text-ink-secondary">
            {`uv sync --all-groups
uv run codetrials console demo-state --scenario github-mcp-ci-agent-trace \\
  --out .codetrials/console/latest/demo-state.json
uv run codetrials console proofs verify-linked
uv run codetrials console report --out console-report.html
uv run codetrials v2.9 readiness`}
          </pre>
          <p className="mt-3">
            The frontend runs alongside it: <span className="font-mono text-ink">cd frontend &amp;&amp; npm install &amp;&amp; npm run dev</span>.
          </p>
        </Anchor>

        <Anchor id="privacy" title="Security & privacy model">
          <p className="mb-4">
            CodeTrials is source-free by construction. It records and shows only categories, buckets,
            hashes, reason codes, and signatures.
          </p>
          <PrivacyBoundaryCard />
        </Anchor>

        <Anchor id="proof" title="Proof model">
          <p className="mb-4">
            Every run produces an HMAC-signed proof binding the telemetry schema, event store,
            incident, and trust evidence. Anyone can re-verify it offline; tampering with any bound
            artifact invalidates the signature.
          </p>
          <div className="flex flex-wrap gap-2">
            <StatusPill label="Signature" value="HMAC-SHA256" tone="cyan" />
            <StatusPill label="Verification" value="offline" tone="good" />
            <StatusPill label="Tamper" value="detected" tone="warn" />
          </div>
          <p className="mt-4">
            <Link href="/proof" className="text-cyan hover:underline">
              Open the proof viewer (incl. tamper demo) →
            </Link>
          </p>
        </Anchor>

        <Anchor id="assessment" title="Assessment workflow">
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              { n: "01", t: "Connect", b: "Point CodeTrials at GitHub, MCP, and CI (fixtures work offline)." },
              { n: "02", t: "Observe", b: "Review sessions, incidents, and trust gaps in the console." },
              { n: "03", t: "Prove", b: "Generate a signed, source-free assessment report." },
            ].map((s) => (
              <Card key={s.n}>
                <div className="font-mono text-xl font-bold text-cyan">{s.n}</div>
                <CardTitle className="mt-1">{s.t}</CardTitle>
                <CardBody className="mt-1">{s.b}</CardBody>
              </Card>
            ))}
          </div>
        </Anchor>

        <Anchor id="reports" title="Sample reports">
          <p>
            See the tangible deliverables in the{" "}
            <Link href="/reports" className="text-cyan hover:underline">
              reports gallery
            </Link>
            . Every sample is labeled and source-free.
          </p>
        </Anchor>

        <Anchor id="setup" title="Developer setup">
          <pre className="overflow-x-auto rounded-xl border border-border bg-bg-secondary p-4 font-mono text-[13px] text-ink-secondary">
            {`# backend
uv sync --all-groups
uv run codetrials --help

# frontend (this app)
cd frontend
npm install
npm run dev        # http://localhost:3000
npm run test       # component + privacy tests
npm run build`}
          </pre>
        </Anchor>
      </main>
      <SiteFooter />
    </>
  );
}
