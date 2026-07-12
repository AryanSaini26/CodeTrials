import { Check, X } from "lucide-react";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";

const NEVER = [
  "source code",
  "raw diffs",
  "raw logs / traces",
  "prompts / completions",
  "tool responses",
  "file paths / repo names",
  "usernames / emails / URLs",
  "secrets / tokens",
];

const ALLOWED = [
  "agent category",
  "source / tool category",
  "permission category",
  "data label",
  "decision category",
  "risk bucket",
  "reason code",
  "artifact hash + proof signature",
];

/** Shows what CodeTrials never stores vs. what it is allowed to show. */
export function PrivacyBoundaryCard() {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Privacy & proof model</CardTitle>
      </CardHeader>
      <CardBody className="grid gap-5 sm:grid-cols-2">
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-crit">
            Never captured or shown
          </p>
          <ul className="space-y-1.5">
            {NEVER.map((item) => (
              <li key={item} className="flex items-center gap-2 text-ink-secondary">
                <X className="h-3.5 w-3.5 shrink-0 text-crit" aria-hidden />
                {item}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-good">
            Source-free evidence
          </p>
          <ul className="space-y-1.5">
            {ALLOWED.map((item) => (
              <li key={item} className="flex items-center gap-2 text-ink-secondary">
                <Check className="h-3.5 w-3.5 shrink-0 text-good" aria-hidden />
                {item}
              </li>
            ))}
          </ul>
        </div>
      </CardBody>
    </Card>
  );
}
