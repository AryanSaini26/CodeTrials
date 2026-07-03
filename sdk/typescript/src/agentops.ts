// CodeTrials AgentOps Control Plane SDK (TypeScript).
//
// Talks to the AgentOps API. Decide which agent to trust for each task, apply guardrails,
// monitor runs for early-warning signals, and fetch/verify proofs.
//
//   import { AgentOpsClient } from "@codetrials/agentops";
//
//   const client = new AgentOpsClient({ baseUrl: "http://localhost:8099" });
//   const routed = await client.routeTask(task);
//   const proof = await client.getAgentOpsProof();
//   const { verified } = await client.verifyAgentOpsProof(proof);

export interface AgentOpsOptions {
  baseUrl: string;
  token?: string;
}

export class AgentOpsClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: AgentOpsOptions) {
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
    body: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  mineAgentOpsTasks(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/tasks/mine", payload);
  }

  classifyAgentOpsTasks(task: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/tasks/classify", task);
  }

  registerAgent(name: string): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/tasks/classify", { agent: name });
  }

  runAgentBenchmark(manifest: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/tasks/mine", manifest);
  }

  buildTrustModel(): Promise<Record<string, unknown>> {
    return this.get("/api/agentops/v1/trust");
  }

  routeTask(task: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/route", task);
  }

  runShadowDecision(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/route", payload);
  }

  evaluateAgentTrace(features: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/monitor/evaluate", { features });
  }

  generateIntervention(monitorResult: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/intervention", monitorResult);
  }

  getAgentOpsProof(): Promise<Record<string, unknown>> {
    return this.get("/api/agentops/v1/proofs/latest");
  }

  verifyAgentOpsProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/agentops/v1/proofs/verify", proof);
  }

  getAgentOpsMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/agentops/v1/metrics");
  }
}
