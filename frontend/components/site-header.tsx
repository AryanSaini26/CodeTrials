import Link from "next/link";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/live", label: "Live" },
  { href: "/change", label: "Change" },
  { href: "/identity", label: "Identity" },
  { href: "/exposure", label: "Exposure" },
  { href: "/control-tower", label: "Control Tower" },
  { href: "/integrations", label: "Integrations" },
  { href: "/assessment", label: "Assessment" },
  { href: "/contracts", label: "Assurance" },
  { href: "/exchange", label: "Exchange" },
  { href: "/signals", label: "Signals" },
  { href: "/demo", label: "Demo" },
  { href: "/console", label: "Console" },
  { href: "/reports", label: "Reports" },
  { href: "/proof", label: "Proof" },
  { href: "/docs/start-here", label: "Docs" },
];

export function SiteHeader({ active }: { active?: string }) {
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-bg/80 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-content items-center gap-5 px-5">
        <Link href="/" className="font-bold tracking-tight text-ink">
          Code<span className="text-cyan">Trials</span>
        </Link>
        <nav className="ml-auto hidden items-center gap-5 sm:flex">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "text-sm text-ink-secondary hover:text-ink",
                active === item.href && "text-ink",
              )}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <Button href="/demo" size="sm" className="ml-auto sm:ml-0">
          View demo
        </Button>
      </div>
    </header>
  );
}
