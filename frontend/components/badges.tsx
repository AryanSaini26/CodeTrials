import { Badge } from "@/components/ui/badge";
import {
  proofTone,
  riskTone,
  TONE_CLASS,
  type ProofStatus,
  type RiskBucket,
  type Tone,
} from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

/** Risk bucket badge: low/medium/high/critical/unknown. */
export function RiskBadge({ risk }: { risk: RiskBucket }) {
  return (
    <Badge tone={riskTone(risk)} dot aria-label={`risk ${risk}`}>
      {risk}
    </Badge>
  );
}

/** Proof status chip: valid/invalid/missing/unknown. */
export function ProofChip({ status }: { status: ProofStatus }) {
  return (
    <Badge tone={proofTone(status)} dot aria-label={`proof ${status}`}>
      proof {status}
    </Badge>
  );
}

/** Monospace hash/ID chip — truncated, full value in the title. */
export function HashChip({ value, label }: { value: string; label?: string }) {
  const short = value.length > 14 ? `${value.slice(0, 8)}…${value.slice(-4)}` : value;
  return (
    <span
      title={value}
      className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-bg-secondary px-2.5 py-1 font-mono text-xs text-ink-secondary"
    >
      {label ? <span className="text-ink-muted">{label}</span> : null}
      <span className="text-ink">{short}</span>
    </span>
  );
}

/** Status pill for the console top bar. */
export function StatusPill({
  label,
  value,
  tone = "muted",
}: {
  label: string;
  value: string;
  tone?: Tone;
}) {
  const t = TONE_CLASS[tone];
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1.5 text-xs">
      <span className={cn("h-2 w-2 rounded-full", t.dot)} />
      <span className="text-ink-muted">{label}</span>
      <span className={cn("font-semibold", t.text)}>{value}</span>
    </span>
  );
}
