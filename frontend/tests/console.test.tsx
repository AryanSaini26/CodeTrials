import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EvidencePanel } from "@/components/evidence-panel";
import { IncidentTimeline } from "@/components/incident-timeline";
import { TrustScoreCard } from "@/components/trust-score-card";
import { consoleState } from "@/lib/data/demo";
import { findForbiddenKeys } from "@/lib/privacy";

describe("console components", () => {
  it("IncidentTimeline shows severity and detection categories", () => {
    render(<IncidentTimeline incident={consoleState.incidents[0]} />);
    expect(screen.getByLabelText(/risk critical/i)).toBeInTheDocument();
    expect(screen.getByText(/network_exfil_pattern/)).toBeInTheDocument();
  });

  it("TrustScoreCard shows score bucket and gaps", () => {
    render(<TrustScoreCard trust={consoleState.trust} />);
    expect(screen.getByText(/Governance gaps/i)).toBeInTheDocument();
    expect(screen.getByText(/mcp_auth_evidence_missing/)).toBeInTheDocument();
    // honesty: readiness, not certification
    expect(screen.getByText(/not a certification/i)).toBeInTheDocument();
  });

  it("EvidencePanel shows proof grid and artifact hashes", () => {
    render(<EvidencePanel evidence={consoleState.evidence} />);
    expect(screen.getByText(/Proof status/i)).toBeInTheDocument();
    expect(screen.getByText(/Artifact hashes/i)).toBeInTheDocument();
  });

  it("console state is source-free", () => {
    expect(findForbiddenKeys(consoleState)).toEqual([]);
  });
});
