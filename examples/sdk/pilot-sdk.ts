// Minimal Production Pilot Runtime SDK example.
//
// Start the dashboard/API locally, then run this from a TypeScript project that
// imports the SDK sources:
//
//   const pilot = new PilotClient({ baseUrl: "http://127.0.0.1:8765" });

import { PilotClient } from "../../sdk/typescript/src/pilot.js";

async function main(): Promise<void> {
  const pilot = new PilotClient({ baseUrl: "http://127.0.0.1:8765" });
  await pilot.initPilot();
  await pilot.ingestPilotMcpEvent({
    event_type: "mcp_tool_call",
    tool_category: "github",
    permission_category: "github_pr_create",
    input_label: "repo_internal",
    output_label: "public",
    decision_category: "allowed",
  });
  const telemetry = await pilot.normalizePilotTelemetry();
  const privacy = await pilot.checkPilotPrivacy(telemetry);
  const health = await pilot.getPilotHealth();
  const metrics = await pilot.getPilotMetrics();
  console.log({
    eventCount: telemetry.event_count,
    privacyValid: privacy.valid,
    healthState: health.state,
    metricsMode: metrics.mode,
  });
}

void main();
