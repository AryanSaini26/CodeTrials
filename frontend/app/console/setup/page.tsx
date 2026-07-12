import { Check, CircleAlert, CircleSlash } from "lucide-react";
import { ConsoleShell } from "@/components/console/console-shell";
import { Card } from "@/components/ui/card";
import { consoleState } from "@/lib/data/demo";
import type { SetupStatus } from "@/lib/data/types";

export const metadata = { title: "Setup — CodeTrials console" };

const ICON: Record<SetupStatus, typeof Check> = {
  healthy: Check,
  warning: CircleAlert,
  missing: CircleSlash,
};
const COLOR: Record<SetupStatus, string> = {
  healthy: "text-good",
  warning: "text-warn",
  missing: "text-ink-muted",
};

export default function SetupPage() {
  const { components } = consoleState.setup;
  return (
    <ConsoleShell
      active="/console/setup"
      title="Setup"
      description="Integration and control health across the connected agent workflow."
    >
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {components.map((c) => {
          const Icon = ICON[c.status];
          return (
            <Card key={c.key} className="flex items-center gap-3">
              <Icon className={`h-5 w-5 shrink-0 ${COLOR[c.status]}`} aria-hidden />
              <div>
                <div className="text-sm font-medium text-ink">{c.label}</div>
                <div className={`text-xs capitalize ${COLOR[c.status]}`}>{c.status}</div>
              </div>
            </Card>
          );
        })}
      </div>
    </ConsoleShell>
  );
}
