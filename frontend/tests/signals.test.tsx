import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  SignalConformancePanel,
  SignalDecisionPanel,
  SignalFlowPanel,
  SignalReliabilityPanel,
} from "@/components/signals/panels";
import { signalsDemo, signalsNarrative } from "@/lib/data/signals";
import { findForbiddenKeys } from "@/lib/privacy";

describe("continuous agent assurance signals frontend", () => {
  it("renders the flow with no shared secret and fact-only framing", () => {
    render(<SignalFlowPanel />);
    expect(screen.getByText(/Signal exchange flow/i)).toBeInTheDocument();
    expect(screen.getAllByText(/no shared secret/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/only the enterprise/i)).toBeInTheDocument();
  });

  it("renders decision, conformance, and reliability panels", () => {
    render(
      <>
        <SignalDecisionPanel />
        <SignalConformancePanel />
        <SignalReliabilityPanel />
      </>,
    );
    expect(screen.getByText(/Receiver decision/i)).toBeInTheDocument();
    expect(screen.getByText(/Conformance & adversarial suite/i)).toBeInTheDocument();
    expect(screen.getByText(/Observed vs. target/i)).toBeInTheDocument();
  });

  it("keeps the signals fixture source-free and honest about targets", () => {
    expect(findForbiddenKeys(signalsDemo)).toEqual([]);
    expect(signalsDemo.no_shared_signing_secret).toBe(true);
    expect(signalsDemo.adversarial.all_blocked).toBe(true);
    // Observed and target are distinct fields (never conflated).
    expect(signalsDemo.reliability.observed_receiver_verify_p95_ms).not.toBe(
      signalsDemo.reliability.target_receiver_verify_p95_ms,
    );
    // No raw tokens or endpoint URLs in the narrative.
    expect(signalsNarrative).not.toMatch(/eyJ|https:\/\/|ghp_/);
  });
});
