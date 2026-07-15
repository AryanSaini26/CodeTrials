import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { IntegrationCenterHero } from "@/components/integrations/hero";
import {
  DestinationProfileGrid,
  EcsEventPreview,
  ExportProofPanel,
  FindingEvidencePanel,
  GitHubIssuePreview,
  IntegrationHealthCard,
  IntegrationNextActionRail,
  JiraTicketPreview,
  LinearTicketPreview,
  OcsfEventPreview,
  PagerDutyPreview,
  SiemEventPreview,
  SlackAlertPreview,
} from "@/components/integrations/panels";
import { EvidenceRoutingGraph } from "@/components/integrations/routing-graph";
import { integrationsDemo, integrationsPrComment } from "@/lib/data/integrations";
import { findForbiddenKeys } from "@/lib/privacy";

describe("integration center frontend", () => {
  it("renders the hero with source-free positioning", () => {
    render(<IntegrationCenterHero />);
    expect(screen.getAllByText(/agentic risk evidence/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/not a SIEM, SOAR, or ticketing system/i)).toBeInTheDocument();
    expect(screen.getByText(/dry-run\/confirm-gated/i)).toBeInTheDocument();
  });

  it("renders the routing graph signature stages", () => {
    render(<EvidenceRoutingGraph />);
    expect(screen.getAllByText(/^Finding$/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Export proof/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Privacy check/i)).toBeInTheDocument();
  });

  it("renders all destination preview panels", () => {
    render(
      <>
        <FindingEvidencePanel />
        <DestinationProfileGrid />
        <OcsfEventPreview />
        <EcsEventPreview />
        <SlackAlertPreview />
        <JiraTicketPreview />
        <LinearTicketPreview />
        <GitHubIssuePreview />
        <PagerDutyPreview />
        <SiemEventPreview />
        <ExportProofPanel />
        <IntegrationHealthCard />
        <IntegrationNextActionRail />
      </>,
    );
    expect(screen.getByText(/Destination profiles/i)).toBeInTheDocument();
    expect(screen.getByText(/OCSF event/i)).toBeInTheDocument();
    expect(screen.getByText(/Slack alert preview/i)).toBeInTheDocument();
    expect(screen.getByText(/SIEM & webhook previews/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Export proof/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/require_proof_before_merge/).length).toBeGreaterThan(0);
  });

  it("previews make clear exports are preview-only and env-name-only", () => {
    render(
      <>
        <DestinationProfileGrid />
        <SlackAlertPreview />
      </>,
    );
    expect(screen.getByText(/secret env-variable/i)).toBeInTheDocument();
    expect(screen.getByText(/not a live send/i)).toBeInTheDocument();
  });

  it("keeps demo fixtures and PR comment source-free", () => {
    expect(findForbiddenKeys(integrationsDemo)).toEqual([]);
    const lower = integrationsPrComment.toLowerCase();
    for (const banned of ["secret", "password", "http://", "https://", "@", "webhook_url",
      "xoxb-", "ghp_"]) {
      expect(lower).not.toContain(banned);
    }
  });
});
