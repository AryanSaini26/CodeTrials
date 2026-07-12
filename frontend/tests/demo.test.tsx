import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ThreatTimeline } from "@/components/demo/threat-timeline";
import { DemoStepPanel } from "@/components/demo/demo-step-panel";
import { evidenceGraph, threatSteps } from "@/lib/data/demo";
import { findForbiddenKeys } from "@/lib/privacy";

describe("threat demo", () => {
  it("renders the first step and switches when a later step is clicked", () => {
    render(<ThreatTimeline steps={threatSteps} />);
    // first step title appears in the panel
    expect(screen.getAllByText(/Agent starts session/i).length).toBeGreaterThan(0);
    // click step 8
    fireEvent.click(screen.getByRole("button", { name: /Proof verifies/i }));
    expect(screen.getAllByText(/Proof verifies/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Step 8 of 8/i)).toBeInTheDocument();
  });

  it("DemoStepPanel shows captured and refused", () => {
    render(<DemoStepPanel step={threatSteps[3]} />);
    expect(screen.getByText(/CodeTrials captured/i)).toBeInTheDocument();
    expect(screen.getByText(/CodeTrials refused to store/i)).toBeInTheDocument();
  });

  it("threat steps and evidence graph are source-free", () => {
    expect(findForbiddenKeys(threatSteps)).toEqual([]);
    expect(findForbiddenKeys(evidenceGraph)).toEqual([]);
  });

  it("evidence graph is the full Agent→…→Proof chain", () => {
    const kinds = evidenceGraph.map((n) => n.kind);
    expect(kinds[0]).toBe("agent");
    expect(kinds[kinds.length - 1]).toBe("proof");
    expect(evidenceGraph).toHaveLength(9);
  });
});
