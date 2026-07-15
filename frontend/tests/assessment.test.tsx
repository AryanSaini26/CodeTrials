import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AssessmentHero } from "@/components/assessment/hero";
import {
  AssessmentNextActionRail,
  AssessmentProofPanel,
  AssessmentReportPreview,
  AssessmentRunTimeline,
  AssessmentScopePanel,
  ConnectionPlanPanel,
  FindingReviewBoard,
  PilotSuccessSummaryPanel,
  RemediationRoadmapPanel,
  SecurityReviewPackagePanel,
} from "@/components/assessment/panels";
import { AssessmentWorkflowStepper } from "@/components/assessment/workflow-stepper";
import { assessmentDemo, assessmentReportSummary } from "@/lib/data/assessment";
import { findForbiddenKeys } from "@/lib/privacy";

describe("assessment workflow frontend", () => {
  it("renders the hero with source-free paid-pilot positioning", () => {
    render(<AssessmentHero />);
    expect(screen.getAllByText(/security assessment/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/never sees source code/i)).toBeInTheDocument();
    expect(screen.getAllByText(/pilot_candidate/i).length).toBeGreaterThan(0);
  });

  it("renders the workflow stepper signature phases", () => {
    render(<AssessmentWorkflowStepper />);
    expect(screen.getAllByText(/^Scope$/).length).toBeGreaterThan(0);
    expect(screen.getByText(/^Renew$/)).toBeInTheDocument();
    expect(screen.getByText(/^Proof$/)).toBeInTheDocument();
  });

  it("renders all assessment panels", () => {
    render(
      <>
        <AssessmentScopePanel />
        <ConnectionPlanPanel />
        <AssessmentRunTimeline />
        <FindingReviewBoard />
        <RemediationRoadmapPanel />
        <AssessmentReportPreview />
        <AssessmentProofPanel />
        <SecurityReviewPackagePanel />
        <PilotSuccessSummaryPanel />
        <AssessmentNextActionRail />
      </>,
    );
    expect(screen.getByText(/Assessment scope/i)).toBeInTheDocument();
    expect(screen.getByText(/Connection plan/i)).toBeInTheDocument();
    expect(screen.getByText(/Finding review/i)).toBeInTheDocument();
    expect(screen.getByText(/Remediation roadmap/i)).toBeInTheDocument();
    expect(screen.getByText(/Security review package/i)).toBeInTheDocument();
    expect(screen.getAllByText(/require_proof_before_merge/).length).toBeGreaterThan(0);
  });

  it("panels make clear the workflow is source-free and not a new engine", () => {
    render(
      <>
        <AssessmentRunTimeline />
        <PilotSuccessSummaryPanel />
      </>,
    );
    expect(screen.getByText(/not a new detection engine/i)).toBeInTheDocument();
    expect(screen.getByText(/no fabricated ROI/i)).toBeInTheDocument();
  });

  it("keeps demo fixtures and report summary source-free", () => {
    expect(findForbiddenKeys(assessmentDemo)).toEqual([]);
    const lower = assessmentReportSummary.toLowerCase();
    for (const banned of ["secret", "password", "http://", "https://", "@", "webhook_url",
      "xoxb-", "ghp_", "roi of", "saved $"]) {
      expect(lower).not.toContain(banned);
    }
  });
});
