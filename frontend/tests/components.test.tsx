import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { HashChip, ProofChip, RiskBadge, StatusPill } from "@/components/badges";
import { PrivacyBoundaryCard } from "@/components/privacy-boundary-card";
import { RecommendedActionRail } from "@/components/recommended-action-rail";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { consoleState } from "@/lib/data/demo";
import { findForbiddenKeys } from "@/lib/privacy";

describe("shared components", () => {
  it("RiskBadge renders the bucket", () => {
    render(<RiskBadge risk="critical" />);
    expect(screen.getByLabelText("risk critical")).toHaveTextContent("critical");
  });

  it("ProofChip renders the status", () => {
    render(<ProofChip status="valid" />);
    expect(screen.getByLabelText("proof valid")).toHaveTextContent("proof valid");
  });

  it("HashChip truncates but keeps the full value in the title", () => {
    render(<HashChip value="ctsensorpf_7ca4ab67ebb0" label="proof" />);
    const el = screen.getByTitle("ctsensorpf_7ca4ab67ebb0");
    expect(el).toHaveTextContent("proof");
    expect(el.textContent).not.toBe("ctsensorpf_7ca4ab67ebb0"); // truncated in view
  });

  it("StatusPill shows label + value", () => {
    render(<StatusPill label="Privacy policy" value="enforced" tone="good" />);
    expect(screen.getByText("Privacy policy")).toBeInTheDocument();
    expect(screen.getByText("enforced")).toBeInTheDocument();
  });

  it("SourceFreeBanner shows the source-free promise + label", () => {
    render(<SourceFreeBanner />);
    expect(screen.getByText(/Source-free mode/i)).toBeInTheDocument();
    expect(screen.getByText("local_demo")).toBeInTheDocument();
  });

  it("PrivacyBoundaryCard lists never-stored and allowed items", () => {
    render(<PrivacyBoundaryCard />);
    expect(screen.getByText(/Never captured or shown/i)).toBeInTheDocument();
    expect(screen.getByText(/Source-free evidence/i)).toBeInTheDocument();
  });

  it("RecommendedActionRail sorts critical first", () => {
    render(<RecommendedActionRail actions={consoleState.recommended_next_actions} />);
    const items = screen.getAllByText(/verify proof|investigate incident|review high risk/i);
    expect(items[0].textContent?.toLowerCase()).toContain("verify proof");
  });
});

describe("demo data is source-free", () => {
  it("has no forbidden keys", () => {
    expect(findForbiddenKeys(consoleState)).toEqual([]);
  });
});
