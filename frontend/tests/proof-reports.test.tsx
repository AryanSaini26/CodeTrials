import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProofViewer } from "@/components/proof-viewer";
import { ReportCard } from "@/components/report-card";
import { sampleProofs, sampleReports } from "@/lib/data/demo";
import { findForbiddenKeys } from "@/lib/privacy";

describe("proof viewer", () => {
  it("shows a valid proof and its verifies/does-not-verify", () => {
    render(<ProofViewer />);
    expect(screen.getByLabelText(/proof valid/i)).toBeInTheDocument();
    expect(screen.getByText(/What this proof verifies/i)).toBeInTheDocument();
    expect(screen.getByText(/What it does not verify/i)).toBeInTheDocument();
  });

  it("switches to the tampered proof and shows invalid", () => {
    render(<ProofViewer />);
    fireEvent.click(screen.getByRole("button", { name: /tampered/i }));
    expect(screen.getByLabelText(/proof invalid/i)).toBeInTheDocument();
    expect(screen.getByText(/verification failed/i)).toBeInTheDocument();
  });

  it("sample proofs are source-free", () => {
    expect(findForbiddenKeys(sampleProofs)).toEqual([]);
  });
});

describe("reports", () => {
  it("ReportCard shows audience, what it proves, and a sample label", () => {
    render(<ReportCard report={sampleReports[0]} />);
    expect(screen.getByText(/Who uses it/i)).toBeInTheDocument();
    expect(screen.getByText(/What it proves/i)).toBeInTheDocument();
    expect(screen.getByText(sampleReports[0].label)).toBeInTheDocument();
  });

  it("sample reports are source-free", () => {
    expect(findForbiddenKeys(sampleReports)).toEqual([]);
  });
});
