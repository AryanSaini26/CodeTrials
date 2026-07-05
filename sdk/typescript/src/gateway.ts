// CodeTrials Agent Access Gateway SDK (TypeScript).
//
// Drive the Gateway flow against a local/self-hosted Gateway API: register agents/tools, attest,
// infer permissions, evaluate policy/calls, create context, plan/issue/revoke fixture credentials,
// analyze data-flow, create approvals, quarantine/kill, and fetch/verify gateway proofs and metrics.
//
//   import { GatewayClient } from "@codetrials/gateway";
//
//   const client = new GatewayClient({ baseUrl: "http://localhost:8099" });
//   const { decision } = await client.evaluateGatewayCall({
//     agent: "claude-code", tool_category: "network",
//     permission_category: "network_access", input_label: "secret_like",
//   });
//   const metrics = await client.getGatewayMetrics();
//
// Responses carry only categories, buckets, labels, decisions, reason codes, hashes, and
// signatures. All operations are local/fixture-based; no real credentials, no real network access.

export interface GatewayOptions {
  baseUrl: string;
  token?: string;
}

export class GatewayClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: GatewayOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.token = options.token;
  }

  private headers(): Record<string, string> {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }
    return headers;
  }

  private async get(path: string): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  private async post(
    path: string,
    payload?: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(payload ?? {}),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  registerGatewayAgent(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/agents", payload);
  }

  registerGatewayTool(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/tools", payload);
  }

  attestGatewayTool(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/attest", payload);
  }

  inferGatewayPermissions(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/permissions/infer", payload);
  }

  evaluateGatewayPolicy(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/policy/evaluate", payload);
  }

  createGatewayContext(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/context", payload);
  }

  planGatewayCredentials(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/credentials/plan", payload);
  }

  issueGatewayCredentials(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/credentials/issue", payload);
  }

  revokeGatewayCredentials(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/credentials/revoke", payload);
  }

  evaluateGatewayCall(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/calls/evaluate", payload);
  }

  analyzeGatewayDataflow(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/dataflow/analyze", payload);
  }

  createGatewayApproval(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/approvals", payload);
  }

  quarantineGatewayTool(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/quarantine", payload);
  }

  killGatewaySession(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/gateway/v1/kill", payload);
  }

  getGatewayProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/gateway/v1/proofs/${proofId}`);
  }

  verifyGatewayProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    const proofId = String(proof["proof_id"] ?? "latest") || "latest";
    return this.post(`/api/gateway/v1/proofs/${proofId}/verify`, proof);
  }

  getGatewayMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/gateway/v1/metrics");
  }
}
