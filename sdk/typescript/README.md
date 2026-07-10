# CodeTrials Runtime SDK (TypeScript)

A minimal preflight client for the CodeTrials Runtime API.

```ts
import { CodeTrialsRuntime } from "@codetrials/runtime";

const runtime = new CodeTrialsRuntime({ baseUrl: "http://localhost:8088" });
const session = await runtime.createSession("claude-code", "Fix auth bug");
const decision = await runtime.preflight(session.session_id, {
  kind: "file_write",
  path: "src/auth/session.ts",
});
if (!decision.allowed) {
  throw new Error(`blocked by CodeTrials: ${decision.reason_code}`);
}
```

Start the API with `codetrials runtime api --port 8088`.

## Incident forensics

```ts
import { IncidentClient } from "@codetrials/runtime";

const incidents = new IncidentClient({ baseUrl: "http://localhost:8765" });
const ingested = await incidents.ingestIncident(signalPayload);
const incidentId = (ingested.incident as Record<string, unknown>).incident_id as string;
await incidents.linkIncidentToRelease(incidentId, releasePayload);
await incidents.analyzeAIChangeAttribution(incidentId);
await incidents.generateRecoveryPlan(incidentId);
await incidents.generatePostmortem(incidentId);
const proof = await incidents.getIncidentProof(incidentId);
await incidents.verifyIncidentProof((proof.proof as Record<string, unknown>).proof_id as string);
```

## Launch Kit

```ts
import { LaunchClient } from "@codetrials/runtime";

const launch = new LaunchClient({ baseUrl: "http://localhost:8765" });
await launch.createLaunchIntake("appsec");
await launch.scoreLaunchIntake();
await launch.generateLaunchScope("github-mcp-ci");
await launch.generateMutualActionPlan();
await launch.generateSuccessCriteria();
await launch.buildLaunchAssessment();
await launch.generateLaunchProposal("design-partner");
await launch.generateLaunchEmail("appsec");
await launch.generateLaunchLinkedin("platform_lead");
await launch.generatePilotSummary();
await launch.draftCaseStudy();
console.log((await launch.getLaunchReadiness()).state);
```
