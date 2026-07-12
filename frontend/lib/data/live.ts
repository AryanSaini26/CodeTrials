// Source-free `pilot_candidate` fixtures for the v3.4 Live GitHub + CI Pilot Bridge.
// Categories, buckets, hashes, states, reason codes, and proof status only.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type LivePilotState =
  | "live_ready"
  | "github_config_invalid"
  | "webhook_normalized"
  | "assurance_run_ready"
  | "ci_template_ready"
  | "pilot_package_ready";

export interface LivePilotStep {
  label: string;
  state: LivePilotState;
  detail: string;
  tone: RiskBucket | "valid";
}

export interface LivePreview {
  title: string;
  state: string;
  summary: string;
  artifactHash: string;
}

export interface LivePilotDemo {
  label: "pilot_candidate";
  mode: "dry_run";
  sourceSystemCategory: "github_app" | "github_actions";
  eventCategory: "pull_request";
  agentSignalBucket: "likely_agent";
  recommendation: "approve_with_evidence";
  proofStatus: ProofStatus;
  healthState: "live_ready";
  permissionProfile: "observe-only";
  ciMode: "comment-only";
  artifactHashes: string[];
  steps: LivePilotStep[];
  checkPreview: LivePreview;
  commentPreview: LivePreview;
  readiness: {
    blockingCount: number;
    advisoryCount: number;
    sourceFreePolicy: "active";
    livePublish: "confirm_gated";
  };
}

export const livePilotDemo: LivePilotDemo = {
  label: "pilot_candidate",
  mode: "dry_run",
  sourceSystemCategory: "github_app",
  eventCategory: "pull_request",
  agentSignalBucket: "likely_agent",
  recommendation: "approve_with_evidence",
  proofStatus: "valid",
  healthState: "live_ready",
  permissionProfile: "observe-only",
  ciMode: "comment-only",
  artifactHashes: [
    "sha256:live-event-7ca4ab",
    "sha256:assurance-9f2a4c",
    "sha256:proof-a17f5b",
  ],
  steps: [
    {
      label: "GitHub event verified",
      state: "webhook_normalized",
      detail: "Delivery, installation, repository, and PR are represented by hashes.",
      tone: "low",
    },
    {
      label: "Assurance run complete",
      state: "assurance_run_ready",
      detail: "v3.3 policy, evidence bundle, and signed proof are reused.",
      tone: "low",
    },
    {
      label: "Check/comment previews ready",
      state: "ci_template_ready",
      detail: "Publishing remains dry-run until explicit confirm-gated commands are used.",
      tone: "medium",
    },
    {
      label: "Pilot package ready",
      state: "pilot_package_ready",
      detail: "Handoff package contains setup notes, sample previews, and proof status.",
      tone: "valid",
    },
  ],
  checkPreview: {
    title: "CodeTrials approved with evidence",
    state: "check_preview_ready",
    summary: "Recommendation approve_with_evidence; proof valid; source-free artifacts linked.",
    artifactHash: "sha256:check-preview-88ad20",
  },
  commentPreview: {
    title: "CodeTrials Agentic Change Assurance",
    state: "pr_comment_preview_ready",
    summary: "Why, scanner evidence, context, risk, proof status, limitations, and next action.",
    artifactHash: "sha256:comment-preview-c14e9d",
  },
  readiness: {
    blockingCount: 0,
    advisoryCount: 2,
    sourceFreePolicy: "active",
    livePublish: "confirm_gated",
  },
};

export const liveNav = [
  { href: "/live", label: "Overview" },
  { href: "/live/github", label: "GitHub" },
  { href: "/live/webhooks", label: "Webhooks" },
  { href: "/live/ci", label: "CI bridge" },
  { href: "/live/runs", label: "Runs" },
  { href: "/live/readiness", label: "Readiness" },
];
