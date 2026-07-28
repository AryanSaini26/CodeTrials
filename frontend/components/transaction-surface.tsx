type TransactionSurfaceProps = {
  title: string;
  description: string;
  facts: readonly string[];
};

export function TransactionSurface({ title, description, facts }: TransactionSurfaceProps) {
  return (
    <main className="mx-auto min-h-screen max-w-5xl px-6 py-16 text-slate-100">
      <p className="mb-4 text-sm font-semibold uppercase tracking-[0.24em] text-cyan-300">
        Verifiable Agent Transactions · v4.9
      </p>
      <h1 className="max-w-4xl text-4xl font-semibold tracking-tight md:text-6xl">{title}</h1>
      <p className="mt-6 max-w-3xl text-lg leading-8 text-slate-300">{description}</p>
      <section className="mt-12 grid gap-4 md:grid-cols-2">
        {facts.map((fact) => (
          <article key={fact} className="rounded-2xl border border-slate-700 bg-slate-900/70 p-6">
            <p className="leading-7 text-slate-200">{fact}</p>
          </article>
        ))}
      </section>
      <p className="mt-12 text-sm text-slate-400">
        Source-free fixture view. External mutations are disabled by default.
      </p>
    </main>
  );
}
