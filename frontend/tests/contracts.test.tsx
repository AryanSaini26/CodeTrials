import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ContractHero } from "@/components/contracts/hero";
import {
  ContractNextActionRail,
  ContractOverviewPanel,
  ContractProofPanel,
  ExceptionsPanel,
  ObjectiveScorecard,
  RemediationPanel,
  RenewalPanel,
  TrendTimeline,
} from "@/components/contracts/panels";
import { contractProofComment, contractsDemo } from "@/lib/data/contracts";
import { findForbiddenKeys } from "@/lib/privacy";

describe("assurance contracts frontend", () => {
  it("renders the hero with source-free assurance positioning", () => {
    render(<ContractHero />);
    expect(screen.getAllByText(/security outcomes are still being met/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/not a new detector/i)).toBeInTheDocument();
    expect(screen.getByText(/never guarantees security/i)).toBeInTheDocument();
  });

  it("renders all contract panels", () => {
    render(
      <>
        <ContractOverviewPanel />
        <ObjectiveScorecard />
        <TrendTimeline />
        <ExceptionsPanel />
        <RemediationPanel />
        <ContractProofPanel />
        <RenewalPanel />
        <ContractNextActionRail />
      </>,
    );
    expect(screen.getByText(/Objective scorecard/i)).toBeInTheDocument();
    expect(screen.getByText(/Assurance proof/i)).toBeInTheDocument();
    expect(screen.getByText(/Renewal readiness/i)).toBeInTheDocument();
    expect(screen.getAllByText(/CT-AUTH-001/).length).toBeGreaterThan(0);
  });

  it("panels make clear no live action and no fabricated ROI", () => {
    render(
      <>
        <RemediationPanel />
        <RenewalPanel />
      </>,
    );
    expect(screen.getByText(/no live action is performed/i)).toBeInTheDocument();
    expect(screen.getByText(/no fabricated ROI/i)).toBeInTheDocument();
  });

  it("keeps demo fixtures and preview source-free", () => {
    expect(findForbiddenKeys(contractsDemo)).toEqual([]);
    const lower = contractProofComment.toLowerCase();
    for (const banned of ["password:", "http://", "https://", "webhook_url",
      "xoxb-", "ghp_", "roi of", "saved $", "guaranteed roi"]) {
      expect(lower).not.toContain(banned);
    }
  });
});
