import Link from "next/link";

export const memoryViews = [
  ["lifecycle", "Memory lifecycle"], ["write", "Write decision"],
  ["authority", "Authority"], ["provenance", "Provenance"],
  ["temporal", "Temporal validity"], ["retrieval", "Retrieval decision"],
  ["context", "Context assembly"], ["influence", "Influence"],
  ["incident", "Poisoning incident"], ["impact", "Impact"],
  ["repair", "Repair"], ["deletion", "Deletion"],
  ["backends", "Backend compatibility"],
] as const;

export function MemoryIntegritySurface({ active = "lifecycle" }: { active?: string }) {
  const label = memoryViews.find(([slug]) => slug === active)?.[1] ?? "Memory Integrity";
  return (
    <main className="mx-auto max-w-6xl px-6 py-16">
      <p className="text-sm uppercase tracking-[0.2em] text-emerald-400">CodeTrials v5.1</p>
      <h1 className="mt-3 text-4xl font-semibold">{label}</h1>
      <p className="mt-4 max-w-3xl text-slate-300">
        Inspect source-free evidence for memory admission, retrieval, causal context, action influence,
        selective repair, and verified forgetting. Fixture evidence is not presented as production proof.
      </p>
      <nav className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-3" aria-label="Memory Integrity views">
        {memoryViews.map(([slug, title]) => (
          <Link className={`rounded-lg border p-4 ${slug === active ? "border-emerald-400" : "border-slate-700"}`}
                href={`/memory/${slug}`} key={slug}>{title}</Link>
        ))}
      </nav>
      <section className="mt-10 rounded-xl border border-slate-700 p-6">
        <h2 className="text-xl font-medium">Source-free evidence</h2>
        <p className="mt-2 text-slate-300">Private memory bytes are never required by this view. Signed hashes, reason codes, validity, authority, and lifecycle status remain independently verifiable.</p>
      </section>
    </main>
  );
}
