import { RiskBadge } from "@/components/badges";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import type { TrustSummary } from "@/lib/data/types";
import { TONE_CLASS, type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const SCORE_TONE: Record<string, Tone> = {
  high: "good",
  medium: "warn",
  low: "crit",
  unknown: "muted",
};

export function TrustScoreCard({ trust }: { trust: TrustSummary }) {
  const tone = SCORE_TONE[trust.trust_score_bucket] ?? "muted";
  return (
    <div className="grid gap-4 md:grid-cols-[240px_1fr]">
      <Card elevated className="flex flex-col justify-between">
        <CardHeader>
          <CardTitle>Trust score</CardTitle>
        </CardHeader>
        <div>
          <div className={cn("text-4xl font-bold capitalize", TONE_CLASS[tone].text)}>
            {trust.trust_score_bucket}
          </div>
          <p className="mt-1 text-sm text-ink-muted">bucket · readiness only, not a certification</p>
        </div>
        <div className="mt-4 grid grid-cols-2 gap-2 text-sm">
          <div className="rounded-lg border border-border bg-panel px-3 py-2">
            <div className="text-ink-muted">Gaps</div>
            <div className="text-lg font-semibold text-ink">{trust.gap_count}</div>
          </div>
          <div className="rounded-lg border border-border bg-panel px-3 py-2">
            <div className="text-ink-muted">Critical</div>
            <div className="text-lg font-semibold text-crit">{trust.critical_gap_count}</div>
          </div>
        </div>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Governance gaps</CardTitle>
          <span className="text-xs text-ink-muted">
            framework: {trust.framework_mapping_status} · questionnaire:{" "}
            {trust.questionnaire_readiness} · audit: {trust.audit_package_status}
          </span>
        </CardHeader>
        <CardBody>
          <ul className="divide-y divide-border/70">
            {trust.gaps.map((gap) => (
              <li key={gap.gap_category} className="flex items-center justify-between gap-3 py-2.5">
                <span className="font-mono text-[13px] text-ink">{gap.gap_category}</span>
                <RiskBadge risk={gap.severity} />
              </li>
            ))}
          </ul>
        </CardBody>
      </Card>
    </div>
  );
}
