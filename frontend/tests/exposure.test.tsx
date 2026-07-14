import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ExposureHero } from "@/components/exposure/hero";
import {
  BlastRadiusSimulatorPanel,
  ControlChokepointPanel,
  CounterfactualPolicySimulator,
  ExposureNextActionRail,
  ExposurePathPanel,
  ExposureProofPanel,
  ExposureRemediationPlan,
  ExposureScorecard,
} from "@/components/exposure/panels";
import { exposureDemo, exposureGraph, exposurePrComment } from "@/lib/data/exposure";
import { findForbiddenKeys } from "@/lib/privacy";

describe("agentic exposure frontend", () => {
  it("renders the hero with source-free positioning", () => {
    render(<ExposureHero />);
    expect(screen.getByText(/what could it break/i)).toBeInTheDocument();
    expect(screen.getByText(/source-free exposure graph/i)).toBeInTheDocument();
    expect(screen.getByText(/never scans real clouds/i)).toBeInTheDocument();
  });

  it("renders the core exposure panels", () => {
    render(
      <>
        <ExposureScorecard />
        <BlastRadiusSimulatorPanel />
        <ExposurePathPanel />
        <ControlChokepointPanel />
        <CounterfactualPolicySimulator />
        <ExposureRemediationPlan />
        <ExposureProofPanel />
        <ExposureNextActionRail />
      </>,
    );
    expect(screen.getByText(/Exposure scorecard/i)).toBeInTheDocument();
    expect(screen.getByText(/Blast-radius simulation/i)).toBeInTheDocument();
    expect(screen.getByText(/Control choke points/i)).toBeInTheDocument();
    expect(screen.getAllByText(/require_mcp_auth/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Signed exposure proof/i)).toBeInTheDocument();
  });

  it("blast-radius panel makes clear it is safe and non-exploitative", () => {
    render(<BlastRadiusSimulatorPanel />);
    expect(screen.getByText(/non-exploitative/i)).toBeInTheDocument();
    expect(screen.getByText(/no exploit payloads/i)).toBeInTheDocument();
  });

  it("remediation panel makes clear it never changes real systems", () => {
    render(<ExposureRemediationPlan />);
    expect(screen.getByText(/never changes real systems/i)).toBeInTheDocument();
  });

  it("keeps demo fixtures, graph, and PR comment source-free", () => {
    expect(findForbiddenKeys(exposureDemo)).toEqual([]);
    expect(findForbiddenKeys(exposureGraph)).toEqual([]);
    const lower = exposurePrComment.toLowerCase();
    for (const banned of ["secret", "token", "password", "http://", "https://", "@"]) {
      expect(lower).not.toContain(banned);
    }
  });
});
