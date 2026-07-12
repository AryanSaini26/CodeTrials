// Dark graphite design tokens (mirrors docs/design/design-system.md and tailwind.config.ts).
// Monospace is reserved for hashes, proof/trace/event IDs, and command snippets.

export const COLORS = {
  bgPrimary: "#070A0F",
  bgSecondary: "#0B111A",
  panel: "#101722",
  panelElevated: "#141D2B",
  border: "#263244",
  textPrimary: "#F4F7FB",
  textSecondary: "#A7B1C2",
  textMuted: "#657286",
  cyan: "#36E4FF",
  green: "#38D996",
  amber: "#F5B849",
  red: "#FF5C7A",
  violet: "#9B7CFF",
  blue: "#6EA8FE",
} as const;

export type RiskBucket = "low" | "medium" | "high" | "critical" | "unknown";
export type ProofStatus = "valid" | "invalid" | "missing" | "unknown" | "present";
export type Tone = "cyan" | "good" | "warn" | "crit" | "info" | "violet" | "muted";

// Tailwind text/border/background class fragments per tone.
export const TONE_CLASS: Record<Tone, { text: string; border: string; bg: string; dot: string }> = {
  cyan: { text: "text-cyan", border: "border-cyan/40", bg: "bg-cyan/10", dot: "bg-cyan" },
  good: { text: "text-good", border: "border-good/40", bg: "bg-good/10", dot: "bg-good" },
  warn: { text: "text-warn", border: "border-warn/40", bg: "bg-warn/10", dot: "bg-warn" },
  crit: { text: "text-crit", border: "border-crit/40", bg: "bg-crit/10", dot: "bg-crit" },
  info: { text: "text-info", border: "border-info/40", bg: "bg-info/10", dot: "bg-info" },
  violet: { text: "text-violet", border: "border-violet/40", bg: "bg-violet/10", dot: "bg-violet" },
  muted: { text: "text-ink-muted", border: "border-border", bg: "bg-panel", dot: "bg-ink-muted" },
};

export function riskTone(risk: RiskBucket): Tone {
  switch (risk) {
    case "low":
      return "good";
    case "medium":
      return "warn";
    case "high":
      return "warn";
    case "critical":
      return "crit";
    default:
      return "muted";
  }
}

export function proofTone(status: ProofStatus): Tone {
  switch (status) {
    case "valid":
      return "cyan";
    case "invalid":
      return "crit";
    case "present":
      return "info";
    default:
      return "muted";
  }
}
