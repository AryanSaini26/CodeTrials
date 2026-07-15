import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ControlTowerHero } from "@/components/control-tower/hero";
import {
  AlertExportPreview,
  ControlTowerNextActionRail,
  ControlTowerProofPanel,
  ControlValidationGrid,
  MobilizationPlanPanel,
  MonthlyReportPreview,
  PolicySloPanel,
  PostureSnapshotCard,
  TicketExportPreview,
  TriagePriorityBoard,
  WeeklyDigestPreview,
} from "@/components/control-tower/panels";
import { controlTowerDemo, controlTowerPrComment } from "@/lib/data/control-tower";
import { findForbiddenKeys } from "@/lib/privacy";

describe("control tower frontend", () => {
  it("renders the hero with source-free positioning", () => {
    render(<ControlTowerHero />);
    expect(screen.getAllByText(/risk posture/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/not a SIEM\/SOAR or ticketing system/i)).toBeInTheDocument();
    expect(screen.getAllByText(/dry-run and confirm-gated/i).length).toBeGreaterThan(0);
  });

  it("renders the core control tower panels", () => {
    render(
      <>
        <PostureSnapshotCard />
        <ControlValidationGrid />
        <PolicySloPanel />
        <TriagePriorityBoard />
        <MobilizationPlanPanel />
        <WeeklyDigestPreview />
        <MonthlyReportPreview />
        <AlertExportPreview />
        <TicketExportPreview />
        <ControlTowerProofPanel />
        <ControlTowerNextActionRail />
      </>,
    );
    expect(screen.getAllByText(/Posture snapshot/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Control validation/i)).toBeInTheDocument();
    expect(screen.getByText(/Policy SLOs/i)).toBeInTheDocument();
    expect(screen.getAllByText(/require_proof_before_merge/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Signed continuous proof/i)).toBeInTheDocument();
  });

  it("alert/ticket previews make clear exports never call external services", () => {
    render(
      <>
        <AlertExportPreview />
        <TicketExportPreview />
      </>,
    );
    expect(screen.getByText(/never calls an external service/i)).toBeInTheDocument();
    expect(screen.getByText(/never opens a real ticket/i)).toBeInTheDocument();
  });

  it("keeps demo fixtures and PR comment source-free", () => {
    expect(findForbiddenKeys(controlTowerDemo)).toEqual([]);
    const lower = controlTowerPrComment.toLowerCase();
    for (const banned of ["secret", "token", "password", "http://", "https://", "@", "webhook"]) {
      expect(lower).not.toContain(banned);
    }
  });
});
