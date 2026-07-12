import { GitBranch, GitPullRequest, ShieldCheck, Workflow } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { livePilotDemo, type LivePilotStep, type LivePreview } from "@/lib/data/live";
import { proofTone, riskTone } from "@/lib/design/tokens";

function toneForStep(step: LivePilotStep) {
  return step.tone === "valid" ? proofTone("valid") : riskTone(step.tone);
}

export function LivePilotHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <GitPullRequest className="h-3.5 w-3.5 text-cyan" /> Live pilot bridge
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          Bring CodeTrials proof into GitHub PRs and CI — source-free.
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          v3.4 receives GitHub and CI events, normalizes them into hashes and buckets, reuses the
          v3.3 Agentic Change Assurance engine, then prepares PR check/comment previews for a
          confirm-gated pilot workflow.
        </p>
        <div className="mt-6 flex flex-wrap gap-2">
          <Badge tone="cyan" dot>
            {livePilotDemo.healthState}
          </Badge>
          <Badge tone="good" dot>
            {livePilotDemo.mode}
          </Badge>
          <Badge tone="muted">{livePilotDemo.label}</Badge>
        </div>
      </div>
      <LiveAssuranceRunGraph />
    </div>
  );
}

export function LiveAssuranceRunGraph() {
  return (
    <Card elevated className="space-y-3">
      <CardHeader>
        <CardTitle>Live assurance flow</CardTitle>
        <Badge tone="cyan">source-free</Badge>
      </CardHeader>
      <div className="space-y-3">
        {livePilotDemo.steps.map((step, index) => (
          <div key={step.state} className="flex gap-3 rounded-xl border border-border bg-bg-secondary p-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-border bg-panel font-mono text-xs text-cyan">
              {index + 1}
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-semibold text-ink">{step.label}</p>
                <Badge tone={toneForStep(step)}>{step.state}</Badge>
              </div>
              <p className="mt-1 text-sm text-ink-secondary">{step.detail}</p>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function GitHubAppSetupPanel() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>GitHub App setup</CardTitle>
        <ShieldCheck className="h-5 w-5 text-cyan" />
      </CardHeader>
      <CardBody>
        <p>
          Profile <code>{livePilotDemo.permissionProfile}</code> uses least-privilege read access
          for event metadata categories. Secret values stay in environment variables.
        </p>
      </CardBody>
    </Card>
  );
}

export function WebhookStatusPanel() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Webhook status</CardTitle>
        <Badge tone="good">verified</Badge>
      </CardHeader>
      <CardBody>
        Delivery, installation, repository, and PR identifiers are represented as hashes; raw event
        bodies are not stored in CodeTrials artifacts.
      </CardBody>
    </Card>
  );
}

export function CiBridgePanel() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>CI bridge</CardTitle>
        <Workflow className="h-5 w-5 text-cyan" />
      </CardHeader>
      <CardBody>
        <p>
          Mode <code>{livePilotDemo.ciMode}</code> generates previews, uploads live artifacts, and
          keeps publishing dry-run until a separate confirm-gated command is used.
        </p>
      </CardBody>
    </Card>
  );
}

export function CheckPreviewCard() {
  return <PreviewCard preview={livePilotDemo.checkPreview} label="GitHub check preview" />;
}

export function PrCommentPreviewCard() {
  return <PreviewCard preview={livePilotDemo.commentPreview} label="PR comment preview" />;
}

function PreviewCard({ preview, label }: { preview: LivePreview; label: string }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{label}</CardTitle>
        <Badge tone="cyan">{preview.state}</Badge>
      </CardHeader>
      <CardBody>
        <p className="font-semibold text-ink">{preview.title}</p>
        <p className="mt-2">{preview.summary}</p>
        <p className="mt-3 font-mono text-xs text-cyan">{preview.artifactHash}</p>
      </CardBody>
    </Card>
  );
}

export function LivePilotReadinessCard() {
  const { readiness } = livePilotDemo;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Readiness</CardTitle>
        <Badge tone="good">{readiness.sourceFreePolicy}</Badge>
      </CardHeader>
      <CardBody>
        <div className="grid gap-3 sm:grid-cols-3">
          <Metric label="Blocking" value={readiness.blockingCount} />
          <Metric label="Advisory" value={readiness.advisoryCount} />
          <Metric label="Publish" value={readiness.livePublish} />
        </div>
      </CardBody>
    </Card>
  );
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-border bg-bg-secondary p-3">
      <p className="text-xs uppercase tracking-wide text-ink-muted">{label}</p>
      <p className="mt-1 font-mono text-sm text-ink">{value}</p>
    </div>
  );
}

export function LiveNextActionRail() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Next actions</CardTitle>
        <GitBranch className="h-5 w-5 text-cyan" />
      </CardHeader>
      <CardBody>
        <ol className="list-decimal space-y-2 pl-4">
          <li>Generate the GitHub App manifest.</li>
          <li>Validate webhook and CI templates.</li>
          <li>Run assurance and preview PR artifacts.</li>
          <li>Package the pilot handoff.</li>
        </ol>
      </CardBody>
    </Card>
  );
}
