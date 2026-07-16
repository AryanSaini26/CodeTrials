import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ExchangeHero } from "@/components/exchange/hero";
import {
  AttackSuitePanel,
  DecisionPanel,
  ExchangeNextActionRail,
  ExchangePipelinePanel,
  FederationPanel,
  PassportPanel,
} from "@/components/exchange/panels";
import { exchangeAdmissionComment, exchangeDemo } from "@/lib/data/exchange";
import { findForbiddenKeys } from "@/lib/privacy";

describe("agent trust exchange frontend", () => {
  it("renders the hero with source-free admission positioning", () => {
    render(<ExchangeHero />);
    expect(
      screen.getAllByText(/provably trustworthy right now/i).length,
    ).toBeGreaterThan(0);
    expect(screen.getByText(/not a new identity provider/i)).toBeInTheDocument();
    expect(screen.getByText(/never issues a/i)).toBeInTheDocument();
  });

  it("renders every exchange panel", () => {
    render(
      <>
        <ExchangePipelinePanel />
        <PassportPanel />
        <DecisionPanel />
        <FederationPanel />
        <AttackSuitePanel />
        <ExchangeNextActionRail />
      </>,
    );
    expect(screen.getByText(/Admission pipeline/i)).toBeInTheDocument();
    expect(screen.getByText("Assurance Passport", { exact: true })).toBeInTheDocument();
    expect(screen.getByText(/Decision & permit/i)).toBeInTheDocument();
    expect(screen.getByText(/Adversarial attack suite/i)).toBeInTheDocument();
  });

  it("shows every attack scenario as blocked", () => {
    render(<AttackSuitePanel />);
    expect(screen.getByText(/8\/8 blocked/i)).toBeInTheDocument();
    expect(exchangeDemo.attack_suite.all_blocked).toBe(true);
  });

  it("keeps the exchange fixture source-free", () => {
    expect(findForbiddenKeys(exchangeDemo)).toEqual([]);
    expect(exchangeAdmissionComment).not.toMatch(/eyJ|spiffe:\/\/[a-z]|ghp_/);
    expect(exchangeAdmissionComment).not.toMatch(/safe agent score/i);
  });
});
