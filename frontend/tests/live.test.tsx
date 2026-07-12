import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  CheckPreviewCard,
  GitHubAppSetupPanel,
  LivePilotHero,
  LivePilotReadinessCard,
  PrCommentPreviewCard,
} from "@/components/live/panels";
import { livePilotDemo } from "@/lib/data/live";
import { findForbiddenKeys } from "@/lib/privacy";

describe("live pilot frontend", () => {
  it("renders the live hero and source-free pilot labels", () => {
    render(<LivePilotHero />);

    expect(screen.getByRole("heading", { name: /Bring CodeTrials proof/i })).toBeInTheDocument();
    expect(screen.getAllByText("pilot_candidate")[0]).toBeInTheDocument();
    expect(screen.getByText("dry_run")).toBeInTheDocument();
    expect(screen.getAllByText("source-free")[0]).toBeInTheDocument();
  });

  it("renders setup, previews, and readiness cards", () => {
    render(
      <div>
        <GitHubAppSetupPanel />
        <CheckPreviewCard />
        <PrCommentPreviewCard />
        <LivePilotReadinessCard />
      </div>,
    );

    expect(screen.getByText("GitHub App setup")).toBeInTheDocument();
    expect(screen.getByText("GitHub check preview")).toBeInTheDocument();
    expect(screen.getByText("PR comment preview")).toBeInTheDocument();
    expect(screen.getByText("Readiness")).toBeInTheDocument();
    expect(screen.getByText("confirm_gated")).toBeInTheDocument();
  });

  it("keeps bundled live data source-free", () => {
    expect(findForbiddenKeys(livePilotDemo)).toEqual([]);
    expect(JSON.stringify(livePilotDemo).toLowerCase()).not.toContain("secret_value");
    expect(JSON.stringify(livePilotDemo).toLowerCase()).not.toContain("repo_name");
  });
});
