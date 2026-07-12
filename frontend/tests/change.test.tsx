import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AgenticChangeHero } from "@/components/change/hero";
import {
  AgentContextPanel,
  AssuranceProofPanel,
  ChangeArtifactHashList,
  ChangeCheckPreview,
  ChangeDemoTimeline,
  ChangeLimitationsCard,
  ChangeRiskCard,
  ChangeSourceFreeBanner,
  ScannerEvidencePanel,
} from "@/components/change/panels";
import { changeDemo, changeGraph } from "@/lib/data/change";
import { findForbiddenKeys } from "@/lib/privacy";

describe("agentic change assurance frontend", () => {
  it("renders the hero with source-free positioning", () => {
    render(<AgenticChangeHero />);
    expect(screen.getByText(/Agentic change assurance/i)).toBeInTheDocument();
    expect(screen.getByText(/source-free change assurance layer/i)).toBeInTheDocument();
    expect(screen.getAllByText(/local_demo/i).length).toBeGreaterThan(0);
  });

  it("renders core assurance panels", () => {
    render(
      <>
        <ChangeRiskCard />
        <ScannerEvidencePanel />
        <AgentContextPanel />
        <AssuranceProofPanel />
        <ChangeArtifactHashList />
        <ChangeDemoTimeline />
        <ChangeLimitationsCard />
        <ChangeSourceFreeBanner />
        <ChangeCheckPreview />
      </>,
    );

    expect(screen.getAllByText(/require_human_review/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/scanner evidence/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Agent \/ tool \/ MCP context/i)).toBeInTheDocument();
    expect(screen.getByText(/Change assurance proof/i)).toBeInTheDocument();
    expect(screen.getByText(/Artifact hash list/i)).toBeInTheDocument();
    expect(screen.getByText(/Demo timeline/i)).toBeInTheDocument();
    expect(screen.getByText(/Limitations/i)).toBeInTheDocument();
    expect(screen.getByText(/action_required/i)).toBeInTheDocument();
  });

  it("uses the full Agent → Change → Tool/MCP → Scanner → ADR → Trust → Policy → Proof chain", () => {
    expect(changeGraph.map((node) => node.kind)).toEqual([
      "agent",
      "change",
      "tool",
      "scanner",
      "adr",
      "trust",
      "policy",
      "proof",
    ]);
  });

  it("change demo data is source-free", () => {
    expect(findForbiddenKeys(changeDemo)).toEqual([]);
    expect(findForbiddenKeys(changeGraph)).toEqual([]);
  });
});
