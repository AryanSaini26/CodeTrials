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
