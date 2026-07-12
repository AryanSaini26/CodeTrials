import * as React from "react";
import { TONE_CLASS, type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

export function Badge({
  tone = "muted",
  className,
  children,
  dot = false,
  "aria-label": ariaLabel,
}: {
  tone?: Tone;
  className?: string;
  children: React.ReactNode;
  dot?: boolean;
  "aria-label"?: string;
}) {
  const t = TONE_CLASS[tone];
  return (
    <span
      aria-label={ariaLabel}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] " +
          "font-bold uppercase tracking-wide",
        t.text,
        t.border,
        t.bg,
        className,
      )}
    >
      {dot ? <span className={cn("h-1.5 w-1.5 rounded-full", t.dot)} /> : null}
      {children}
    </span>
  );
}
