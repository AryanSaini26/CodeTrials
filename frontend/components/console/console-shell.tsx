import Link from "next/link";
import { StatusPill } from "@/components/badges";
import { RecommendedActionRail } from "@/components/recommended-action-rail";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { consoleState } from "@/lib/data/demo";
import type { RecommendedAction } from "@/lib/data/types";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/console", label: "Overview" },
  { href: "/console/setup", label: "Setup" },
  { href: "/console/sessions", label: "Sessions" },
  { href: "/console/incidents", label: "Incidents" },
  { href: "/console/trust", label: "Trust" },
  { href: "/console/evidence", label: "Evidence" },
];

/** Console top status bar — the source-free posture pills. */
export function ConsoleStatusBar() {
  return (
    <div className="flex flex-wrap items-center gap-2 border-b border-border pb-4">
      <StatusPill label="Source-free mode" value="active" tone="cyan" />
      <StatusPill label="Privacy policy" value="enforced" tone="good" />
      <StatusPill label="Event store" value="verified" tone="good" />
      <StatusPill label="Linked proofs" value="valid" tone="cyan" />
      <StatusPill label="Demo data" value="local_demo" tone="muted" />
    </div>
  );
}

export function ConsoleShell({
  active,
  title,
  description,
  children,
  actions = consoleState.recommended_next_actions,
  showRail = true,
}: {
  active: string;
  title: string;
  description?: string;
  children: React.ReactNode;
  actions?: RecommendedAction[];
  showRail?: boolean;
}) {
  return (
    <>
      <SiteHeader active="/console" />
      <div className="mx-auto max-w-content px-5 py-6">
        <ConsoleStatusBar />
        <div
          className={cn(
            "mt-5 grid items-start gap-6",
            showRail ? "lg:grid-cols-[200px_1fr_260px]" : "lg:grid-cols-[200px_1fr]",
          )}
        >
          <nav className="flex flex-col gap-1 lg:sticky lg:top-20" aria-label="Console">
            {NAV.map((item) => (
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
            <h1 className="text-2xl font-bold text-ink">{title}</h1>
            {description ? <p className="mt-1 max-w-2xl text-ink-secondary">{description}</p> : null}
            <div className="mt-5">{children}</div>
          </main>

          {showRail ? (
            <div className="lg:sticky lg:top-20">
              <RecommendedActionRail actions={actions} />
            </div>
          ) : null}
        </div>
      </div>
      <SiteFooter />
    </>
  );
}
