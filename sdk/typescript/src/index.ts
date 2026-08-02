// CodeTrials Runtime SDK (TypeScript) — minimal preflight client.
//
// Talks to the CodeTrials Runtime API. Use it to ask whether a proposed agent
// action is allowed before executing it.
//
//   import { CodeTrialsRuntime } from "@codetrials/runtime";
//
//   const runtime = new CodeTrialsRuntime({ baseUrl: "http://localhost:8088" });
//   const session = await runtime.createSession("claude-code", "Fix auth bug");
//   const decision = await runtime.preflight(session.session_id, {
//     kind: "file_write",
//     path: "src/auth/session.ts",
//   });
//   if (decision.allowed) {
//     // proceed
//   }

export interface Decision {
  decision: string;
  reason_code: string;
  allowed: boolean;
  enforced: boolean;
}

export interface Session {
  session_id: string;
  status: string;
}

export interface RuntimeOptions {
  baseUrl: string;
  token?: string;
  mode?: "observe" | "warn" | "enforce";
}

export class CodeTrialsRuntime {
  private baseUrl: string;
  private token?: string;
  private mode: string;

  constructor(options: RuntimeOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.token = options.token;
    this.mode = options.mode ?? "enforce";
  }

  private headers(): Record<string, string> {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }
    return headers;
  }

  async createSession(agent: string, intent: string): Promise<Session> {
    const response = await fetch(`${this.baseUrl}/api/runtime/sessions`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify({ agent, intent }),
    });
    if (!response.ok) {
      throw new Error(`createSession failed: ${response.status}`);
    }
    return (await response.json()) as Session;
  }

  async preflight(
    sessionId: string,
    source: Record<string, unknown>,
  ): Promise<Decision> {
    const response = await fetch(`${this.baseUrl}/api/runtime/actions/preflight`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify({ session_id: sessionId, source, mode: this.mode }),
    });
    if (!response.ok) {
      throw new Error(`preflight failed: ${response.status}`);
    }
    return (await response.json()) as Decision;
  }
}

// CodeTrials Intelligence SDK exports.
export * from "./intelligence.js";

// CodeTrials Context Firewall SDK exports.
export * from "./context.js";

// CodeTrials Agent Execution Kernel SDK exports.
export * from "./kernel.js";

// CodeTrials Verified Remediation SDK exports.
export * from "./remediation.js";

// CodeTrials AppSec Digital Twin + Validation Lab SDK exports.
export * from "./appsec.js";

// CodeTrials AI Release Assurance Control Plane SDK exports.
export * from "./release.js";

// CodeTrials AI Change Incident Forensics SDK exports.
export * from "./incident.js";

// CodeTrials AgentOps Control Plane SDK exports.
export * from "./agentops.js";

// CodeTrials AgentOps Rollout Intelligence SDK exports.
export * from "./rollout.js";

// CodeTrials Agentic WorkGraph SDK exports.
export * from "./workgraph.js";

// CodeTrials Verified Agent Skillchain SDK exports.
export * from "./skillchain.js";

// CodeTrials Agent Access Gateway SDK exports.
export * from "./gateway.js";

// CodeTrials Production Pilot Runtime SDK exports.
export * from "./pilot.js";

// CodeTrials Enterprise Agent Security Gateway SDK exports.
export * from "./enterprise.js";

// CodeTrials Continuous Agent Red Team SDK exports.
export * from "./redteam.js";
export * from "./adr.js";
export * from "./trust.js";

// CodeTrials Agent Telemetry Sensor Runtime SDK exports.
export * from "./sensor.js";

// CodeTrials Unified Console SDK exports.
export * from "./console.js";

// CodeTrials Launch Kit SDK exports.
export * from "./launch.js";

// CodeTrials Public Launch Surface SDK exports.
export * from "./market.js";

// CodeTrials Agentic Change Assurance SDK exports.
export * from "./change.js";

// CodeTrials Live GitHub + CI Pilot Bridge SDK exports.
export * from "./live.js";

// CodeTrials MCP Trust Fabric SDK exports.
export * from "./mcp-trust.js";

// CodeTrials Agentic Exposure Management SDK exports.
export * from "./exposure.js";

// CodeTrials Control Tower SDK exports.
export * from "./control-tower.js";

// CodeTrials Evidence Router SDK exports.
export * from "./evidence-router.js";

// CodeTrials Assessment SDK exports.
export * from "./assessment.js";

// CodeTrials Assurance Contracts SDK exports.
export * from "./contracts.js";

// CodeTrials Agent Trust Exchange SDK exports.
export * from "./exchange.js";

// CodeTrials Signal Exchange SDK exports.
export * from "./signals.js";

// CodeTrials Agent Assurance AuditOps SDK exports.
export * from "./auditops.js";

// CodeTrials Verifiable Agent Runtime SDK exports.
export * from "./attestation.js";

// CodeTrials Verifiable Agent Transactions SDK exports.
export * from "./transactions.js";

// CodeTrials Operational Twin SDK exports.
export * from "./twin.js";

// CodeTrials Verifiable Agent Memory SDK exports.
export * from "./memory-integrity.js";
