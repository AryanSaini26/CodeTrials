import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  BilateralPanel,
  DecisionsPanel,
  PerformancePanel,
  PilotAttackPanel,
} from "@/components/exchange/pilot-panels";
import { exchangePilotDemo, pilotNarrative } from "@/lib/data/exchange-pilot";
import { findForbiddenKeys } from "@/lib/privacy";

describe("external agent trust pilot frontend", () => {
  it("renders the bilateral flow with no shared secret", () => {
    render(<BilateralPanel />);
    expect(screen.getByText(/Bilateral pilot flow/i)).toBeInTheDocument();
    expect(screen.getByText(/no shared secret/i)).toBeInTheDocument();
  });

  it("renders decisions, attack suite, and performance panels", () => {
    render(
      <>
        <DecisionsPanel />
        <PilotAttackPanel />
        <PerformancePanel />
      </>,
    );
    expect(screen.getByText(/Admission decisions/i)).toBeInTheDocument();
    expect(screen.getByText(/13\/13 blocked/i)).toBeInTheDocument();
    expect(screen.getByText(/Observed vs. target/i)).toBeInTheDocument();
  });

  it("keeps the pilot fixture source-free and honest about targets", () => {
    expect(findForbiddenKeys(exchangePilotDemo)).toEqual([]);
    expect(exchangePilotDemo.no_shared_signing_secret).toBe(true);
    expect(exchangePilotDemo.attack_suite.all_blocked).toBe(true);
    // Observed and target are distinct fields (never conflated).
    expect(exchangePilotDemo.performance.observed_verify_p95_ms).not.toBe(
      exchangePilotDemo.performance.target_verify_p95_ms,
    );
    expect(pilotNarrative).not.toMatch(/eyJ|ghp_|-----BEGIN/);
  });
});
