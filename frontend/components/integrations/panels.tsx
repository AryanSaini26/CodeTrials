import { ArrowRight } from "lucide-react";
import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { integrationsDemo, type IntegrationsDemo } from "@/lib/data/integrations";
import { cn } from "@/lib/utils";

const CHECK_STATUS_CLASS: Record<string, string> = {
  pass: "text-good",
  warn: "text-warn",
  fail: "text-crit",
};

export function FindingEvidencePanel({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Finding &amp; evidence</CardTitle>
        <HashChip value={d.finding_hash} label="finding" />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        <span className="font-mono text-ink">{d.source_system_category}</span> ·{" "}
        <span className="font-mono text-ink">{d.finding_category}</span>
      </p>
      <div className="mt-3 flex items-center gap-2">
        <RiskBadge risk={d.severity_bucket} />
        <ProofChip status={d.proof_status_bucket} />
        <Badge tone="cyan">{d.route_state}</Badge>
      </div>
      <p className="mt-3 text-xs text-ink-muted">routing policy · {d.routing_policy}</p>
    </Card>
  );
}

export function DestinationProfileGrid({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Destination profiles</CardTitle>
        <span className="text-xs text-ink-muted">{d.profiles.length} profiles</span>
      </CardHeader>
      <div className="grid grid-cols-1 gap-1.5 text-sm sm:grid-cols-2">
        {d.profiles.map((p) => (
          <div
            key={p.name}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">{p.name}</span>
            <Badge tone="muted">{p.destination_category}</Badge>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Capabilities and secret env-variable <em>names</em> only — never channels, project keys,
        service IDs, tokens, or URLs.
      </p>
    </Card>
  );
}

function EventCard({ title, category, hash, extra }: {
  title: string; category: string; hash: string; extra?: string;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <Badge tone="cyan">{category}</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">{extra ?? "Source-free normalized event."}</p>
      <div className="mt-3">
        <HashChip value={hash} label="payload" />
      </div>
    </Card>
  );
}

export function OcsfEventPreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <EventCard title="OCSF event" category={d.ocsf.event_schema_category} hash={d.ocsf.payload_hash}
      extra={`severity_id ${d.ocsf.severity_id} · Findings category`} />
  );
}

export function EcsEventPreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <EventCard title="ECS event" category={d.ecs.event_schema_category} hash={d.ecs.payload_hash}
      extra={`custom namespace · ${d.ecs.namespace}.*`} />
  );
}

export function SlackAlertPreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Slack alert preview</CardTitle>
        <RiskBadge risk={d.slack.severity_bucket} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        {d.slack.alert_category} · {d.slack.block_count} Block Kit sections + top-level text fallback.
      </p>
      <div className="mt-3">
        <HashChip value={d.slack.payload_hash} label="payload" />
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        No channel IDs, user IDs, emails, or webhook URLs. Preview only; not a live send.
      </p>
    </Card>
  );
}

export function JiraTicketPreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Jira ticket preview</CardTitle>
        <RiskBadge risk={d.jira.priority_bucket} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">{d.jira.ticket_category}</p>
      <p className="mt-1 text-xs text-ink-muted">remediation · {d.jira.remediation_category}</p>
      <div className="mt-3">
        <HashChip value={d.jira.payload_hash} label="payload" />
      </div>
      <p className="mt-3 text-xs text-ink-muted">No project keys, repo names, URLs, or users.</p>
    </Card>
  );
}

export function LinearTicketPreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Linear ticket preview</CardTitle>
        <RiskBadge risk={d.linear.priority_bucket} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">{d.linear.ticket_category}</p>
      <div className="mt-3">
        <HashChip value={d.linear.payload_hash} label="payload" />
      </div>
      <p className="mt-3 text-xs text-ink-muted">No team IDs, URLs, or users.</p>
    </Card>
  );
}

export function GitHubIssuePreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>GitHub preview</CardTitle>
        <Badge tone="crit">{d.github.check_conclusion}</Badge>
      </CardHeader>
      <div className="flex flex-wrap gap-1.5">
        {d.github.label_categories.map((l) => (
          <span key={l} className="rounded border border-border bg-panel px-1.5 py-0.5 font-mono text-[11px] text-ink-secondary">
            {l}
          </span>
        ))}
      </div>
      <div className="mt-3">
        <HashChip value={d.github.payload_hash} label="payload" />
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Issue, check-run, and PR comment previews. No repo names, SHAs, or URLs.
      </p>
    </Card>
  );
}

export function PagerDutyPreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>PagerDuty preview</CardTitle>
        <Badge tone="warn">{d.pagerduty.urgency_bucket} urgency</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">{d.pagerduty.incident_category}</p>
      <p className="mt-1 text-xs text-ink-muted">response · {d.pagerduty.response_category}</p>
      <div className="mt-3">
        <HashChip value={d.pagerduty.payload_hash} label="payload" />
      </div>
      <p className="mt-3 text-xs text-ink-muted">No service IDs, routing keys, URLs, or users.</p>
    </Card>
  );
}

export function SiemEventPreview({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  const rows: { name: string; hash: string }[] = [
    { name: "Splunk HEC", hash: d.siem.splunk_hash },
    { name: "Elastic ECS", hash: d.siem.elastic_hash },
    { name: "Datadog event", hash: d.siem.datadog_hash },
    { name: "Generic webhook", hash: d.siem.webhook_hash },
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>SIEM &amp; webhook previews</CardTitle>
        <Badge tone="cyan">siem</Badge>
      </CardHeader>
      <div className="grid grid-cols-1 gap-1.5 text-sm">
        {rows.map((r) => (
          <div key={r.name} className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5">
            <span className="text-ink-secondary">{r.name}</span>
            <HashChip value={r.hash} label="payload" />
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">No HEC tokens, API keys, indices, or URLs.</p>
    </Card>
  );
}

export function ExportProofPanel({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Export proof</CardTitle>
        <ProofChip status="valid" />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Signs exactly what would be routed — not global safety. Mode ·{" "}
        <span className="font-mono text-ink">{d.export_proof.export_mode_bucket}</span>.
      </p>
      <div className="mt-3 space-y-1.5">
        {d.export_proof.covered.map((c) => (
          <div key={c.name} className="flex items-center justify-between text-sm">
            <span className="text-ink-secondary">{c.name}</span>
            <HashChip value={c.hash} />
          </div>
        ))}
      </div>
      <div className="mt-3">
        <HashChip value={d.export_proof.signature} label="signature" />
      </div>
    </Card>
  );
}

export function IntegrationHealthCard({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Integration health</CardTitle>
        <Badge tone={d.health.blocking_failure_count === 0 ? "good" : "crit"}>
          {d.health.state}
        </Badge>
      </CardHeader>
      <p className="text-sm text-ink-muted">
        {d.health.blocking_failure_count} blocking · {d.health.advisory_issue_count} advisory
      </p>
      <div className="mt-3 grid grid-cols-1 gap-1 text-sm sm:grid-cols-2">
        {d.health.checks.map((c) => (
          <div key={c.name} className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5">
            <span className="text-[12px] text-ink-secondary">{c.name}</span>
            <span className={cn("font-mono text-[11px]", CHECK_STATUS_CLASS[c.status] ?? "text-ink-muted")}>
              {c.status}
            </span>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Check statuses and env-name presence only. Never prints secret values.
      </p>
    </Card>
  );
}

export function IntegrationNextActionRail({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Next actions</CardTitle>
      </CardHeader>
      <ul className="space-y-2 text-sm text-ink-secondary">
        {d.next_actions.map((a) => (
          <li key={a} className="flex items-start gap-2">
            <ArrowRight className="mt-0.5 h-4 w-4 shrink-0 text-cyan" />
            <span className="font-mono text-[12.5px]">{a}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function IntegrationSourceFreeBanner() {
  return <SourceFreeBanner />;
}

export function IntegrationDemoTimeline({ d = integrationsDemo }: { d?: IntegrationsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Demo timeline</CardTitle>
        <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
          local_demo
        </span>
      </CardHeader>
      <ol className="space-y-2 text-sm text-ink-secondary">
        {d.stages.map((s, i) => (
          <li key={s.key} className="flex items-center gap-2">
            <span className="font-mono text-[11px] text-cyan">{i + 1}</span>
            <span className="font-semibold text-ink">{s.label}</span>
            <span className="text-xs text-ink-muted">{s.detail}</span>
          </li>
        ))}
      </ol>
    </Card>
  );
}
