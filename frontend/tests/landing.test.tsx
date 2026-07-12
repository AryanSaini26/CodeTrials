import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Home from "@/app/page";
import { FAKE_CLAIM_PHRASES, FORBIDDEN_SUBSTRINGS } from "@/lib/privacy";

describe("landing page", () => {
  it("has the hero headline and both CTAs", () => {
    render(<Home />);
    expect(
      screen.getByRole("heading", {
        name: /Security and trust evidence for AI coding agents/i,
        level: 1,
      }),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Request assessment call/i)[0]).toBeInTheDocument();
    expect(screen.getAllByText(/View interactive demo|View demo/i)[0]).toBeInTheDocument();
  });

  it("shows the Evidence Graph narrative", () => {
    render(<Home />);
    expect(
      screen.getByText(/Agent → Tool → Permission → Decision → Incident → Trust Gap → Proof/),
    ).toBeInTheDocument();
  });

  it("shows the source-free / privacy model", () => {
    render(<Home />);
    expect(screen.getByText(/Never captured or shown/i)).toBeInTheDocument();
    expect(screen.getByText(/Source-free evidence/i)).toBeInTheDocument();
  });

  it("contains no forbidden substrings or fake claims", () => {
    const { container } = render(<Home />);
    const text = container.textContent?.toLowerCase() ?? "";
    for (const bad of FORBIDDEN_SUBSTRINGS) {
      expect(text).not.toContain(bad.toLowerCase());
    }
    for (const phrase of FAKE_CLAIM_PHRASES) {
      expect(text).not.toContain(phrase);
    }
  });

  it("labels demo data", () => {
    render(<Home />);
    expect(screen.getAllByText(/local_demo/i).length).toBeGreaterThan(0);
  });
});
