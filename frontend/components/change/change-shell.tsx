import Link from "next/link";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { ChangeRecommendationRail } from "@/components/change/panels";
import { cn } from "@/lib/utils";

const CHANGE_NAV = [
  { href: "/change", label: "Overview" },
  { href: "/change/evidence", label: "Evidence" },
  { href: "/change/policy", label: "Policy" },
  { href: "/change/scanners", label: "Scanners" },
  { href: "/change/conflicts", label: "Conflicts" },
  { href: "/change/proof", label: "Proof" },
  { href: "/change/demo", label: "Demo" },
];

export function ChangeShell({
  active,
  title,
  description,
  children,
  showRail = true,
}: {
  active: string;
  title: string;
  description?: string;
  children: React.ReactNode;
  showRail?: boolean;
}) {
  return (
    <>
      <SiteHeader active="/change" />
      <div className="mx-auto max-w-content px-5 py-6">
        <SourceFreeBanner />
        <div
          className={cn(
            "mt-5 grid items-start gap-6",
            showRail ? "lg:grid-cols-[200px_1fr_260px]" : "lg:grid-cols-[200px_1fr]",
          )}
        >
          <nav className="flex flex-col gap-1 lg:sticky lg:top-20" aria-label="Change assurance">
            {CHANGE_NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "rounded-lg px-3 py-2 text-sm",
                  item.href === active
                    ? "border border-border bg-panel text-ink"
                    : "text-ink-secondary hover:text-ink",
                )}
              >
                {item.label}
              </Link>
            ))}
          </nav>

          <main>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">
              Agentic Change Assurance · local_demo
            </p>
            <h1 className="mt-1 text-2xl font-bold text-ink">{title}</h1>
            {description ? <p className="mt-1 max-w-2xl text-ink-secondary">{description}</p> : null}
            <div className="mt-5">{children}</div>
          </main>

          {showRail ? (
            <div className="lg:sticky lg:top-20">
              <ChangeRecommendationRail />
            </div>
          ) : null}
        </div>
      </div>
      <SiteFooter />
    </>
  );
}
