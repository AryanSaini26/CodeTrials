// Placeholder landing page — the full landing experience ships in Batch 3.
export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen max-w-content flex-col items-center justify-center gap-4 px-5 text-center">
      <span className="rounded-full border border-border bg-panel px-3 py-1 text-xs font-semibold uppercase tracking-widest text-ink-muted">
        local_demo
      </span>
      <h1 className="text-balance text-4xl font-bold sm:text-5xl">
        Security and trust evidence for AI coding agents.
      </h1>
      <p className="max-w-2xl text-ink-secondary">
        Source-free telemetry, risk detection, and signed proofs across GitHub, MCP, CI, and agent
        workflows.
      </p>
      <p className="font-mono text-sm text-cyan">
        Agent → Tool → Permission → Decision → Incident → Trust Gap → Proof
      </p>
    </main>
  );
}
