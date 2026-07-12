import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-border">
      <div className="mx-auto flex max-w-content flex-col gap-3 px-5 py-8 text-sm text-ink-muted sm:flex-row sm:items-center">
        <div>
          Code<span className="text-cyan">Trials</span>
          <span className="ml-2">Security and trust evidence for AI coding agents.</span>
        </div>
        <div className="flex flex-wrap gap-4 sm:ml-auto">
          <Link href="/demo" className="hover:text-ink">
            Demo
          </Link>
          <Link href="/console" className="hover:text-ink">
            Console
          </Link>
          <Link href="/proof" className="hover:text-ink">
            Proof
          </Link>
          <Link href="/docs/start-here" className="hover:text-ink">
            Docs
          </Link>
        </div>
        <span className="font-mono text-xs text-ink-muted sm:ml-4">local_demo · source-free</span>
      </div>
    </footer>
  );
}
