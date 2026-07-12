import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import StartHerePage from "@/app/docs/start-here/page";
import { FAKE_CLAIM_PHRASES } from "@/lib/privacy";

describe("docs/start-here", () => {
  it("has the required evaluator sections", () => {
    render(<StartHerePage />);
    for (const heading of [
      /What is CodeTrials\?/i,
      /60-second demo/i,
      /Local demo path/i,
      /Security & privacy model/i,
      /Proof model/i,
      /Assessment workflow/i,
      /Sample reports/i,
      /Developer setup/i,
    ]) {
      expect(screen.getAllByText(heading).length).toBeGreaterThan(0);
    }
  });

  it("shows the local demo command path", () => {
    render(<StartHerePage />);
    expect(screen.getByText(/uv run codetrials console demo-state/)).toBeInTheDocument();
  });

  it("makes no fake claims", () => {
    const { container } = render(<StartHerePage />);
    const text = container.textContent?.toLowerCase() ?? "";
    for (const phrase of FAKE_CLAIM_PHRASES) {
      expect(text).not.toContain(phrase);
    }
  });
});
