import { Fragment } from "react";
import { ChevronRight } from "lucide-react";
import { TONE_CLASS, type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const CHAIN: { label: string; sub: string; tone: Tone }[] = [
  { label: "Agent", sub: "claude_code", tone: "cyan" },
  { label: "Tool", sub: "network", tone: "warn" },
  { label: "Permission", sub: "network_access", tone: "warn" },
  { label: "Decision", sub: "approval_required", tone: "warn" },
  { label: "Incident", sub: "suspicious_tool_chain", tone: "crit" },
  { label: "Trust gap", sub: "mcp_auth_missing", tone: "warn" },
  { label: "Proof", sub: "valid", tone: "cyan" },
];

/** Compact source-free preview of the Evidence Graph chain. */
export function EvidenceChain() {
  return (
    <div className="flex flex-wrap items-center gap-2">
      {CHAIN.map((node, i) => (
        <Fragment key={node.label}>
          <div
            className={cn(
              "rounded-xl border bg-panel px-3 py-2",
              TONE_CLASS[node.tone].border,
            )}
          >
            <div className="text-[11px] uppercase tracking-wide text-ink-muted">{node.label}</div>
            <div className={cn("font-mono text-[13px]", TONE_CLASS[node.tone].text)}>{node.sub}</div>
          </div>
          {i < CHAIN.length - 1 ? (
            <ChevronRight className="h-4 w-4 shrink-0 text-ink-muted" aria-hidden />
          ) : null}
        </Fragment>
      ))}
    </div>
  );
}
