import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { IdentityHero } from "@/components/identity/hero";
import {
  AccessReviewPanel,
  AuthorizationEnvelopePanel,
  DelegationPanel,
  IdentityClaimsPanel,
  IdentityDecisionCard,
  IdentityLimitationsCard,
  IdentityProofPanel,
  ScopeRiskPanel,
  TemporalValidityPanel,
} from "@/components/identity/panels";
import { identityDemo, identityGraph, identityPrComment } from "@/lib/data/identity";
import { findForbiddenKeys } from "@/lib/privacy";

describe("agent identity & authorization frontend", () => {
  it("renders the hero with source-free positioning", () => {
    render(<IdentityHero />);
    expect(screen.getAllByText(/authorized/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/source-free authorization evidence layer/i)).toBeInTheDocument();
    expect(screen.getByText(/does not replace Okta/i)).toBeInTheDocument();
  });

  it("renders the core authorization panels", () => {
    render(
      <>
        <IdentityDecisionCard />
        <AuthorizationEnvelopePanel />
        <DelegationPanel />
        <ScopeRiskPanel />
        <TemporalValidityPanel />
        <AccessReviewPanel />
        <IdentityClaimsPanel />
        <IdentityProofPanel />
        <IdentityLimitationsCard />
      </>,
    );
    expect(screen.getAllByText(/require_human_approval/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Authorization envelope/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Delegation chain/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Scope risk/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Signed proof/i).length).toBeGreaterThan(0);
  });

  it("access review makes clear it never grants or revokes real access", () => {
    render(<AccessReviewPanel />);
    expect(screen.getByText(/never grants or revokes real access/i)).toBeInTheDocument();
  });

  it("keeps the demo fixtures, graph, and PR comment source-free", () => {
    expect(findForbiddenKeys(identityDemo)).toEqual([]);
    expect(findForbiddenKeys(identityGraph)).toEqual([]);
    const lower = identityPrComment.toLowerCase();
    for (const banned of ["secret", "token", "password", "http://", "https://", "@"]) {
      expect(lower).not.toContain(banned);
    }
  });
});
