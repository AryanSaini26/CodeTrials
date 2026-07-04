// CodeTrials Agentic WorkGraph SDK (TypeScript).
//
// Drive the WorkGraph flow: create a requirement, analyze impact, compile/simulate/route/run/verify/
// integrate a graph, run the release gate, fetch/verify the proof, and compile/match playbooks.
//
//   import { WorkGraphClient } from "@codetrials/workgraph";
//
//   const client = new WorkGraphClient({ baseUrl: "http://localhost:8099" });
//   const { workgraph } = await client.compileWorkGraph({ text: "Add billing usage limits" });
//   const proof = await client.getWorkGraphProof();
//   const { verified } = await client.verifyWorkGraphProof(proof);
//
// Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures.
// Running a graph via the API is fixture-mode only.

export interface WorkGraphOptions {
  baseUrl: string;
  token?: string;
}

export class WorkGraphClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: WorkGraphOptions) {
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
    body: Record<string, unknown> = {},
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

  createWorkGraphRequirement(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/workgraph/v1/requirements", payload);
  }

  analyzeWorkGraphImpact(requirement: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/workgraph/v1/impact", requirement);
  }

  compileWorkGraph(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/workgraph/v1/compile", payload);
  }

  validateWorkGraph(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/workgraph/v1/graphs/${graphId}`);
  }

  simulateWorkGraph(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/workgraph/v1/graphs/${graphId}/simulate`);
  }

  routeWorkGraphNodes(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/workgraph/v1/graphs/${graphId}/route`);
  }

  runWorkGraph(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/workgraph/v1/graphs/${graphId}/run`);
  }

  verifyWorkGraph(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/workgraph/v1/graphs/${graphId}/verify`);
  }

  integrateWorkGraph(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/workgraph/v1/graphs/${graphId}/integrate`);
  }

  runWorkGraphReleaseGate(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/workgraph/v1/graphs/${graphId}/release-gate`);
  }

  getWorkGraphProof(graphId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/workgraph/v1/graphs/${graphId}/proof`);
  }

  verifyWorkGraphProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    const proofId = (proof["proof_id"] as string) ?? "latest";
    return this.post(`/api/workgraph/v1/proofs/${proofId}/verify`, proof);
  }

  compileWorkGraphPlaybook(): Promise<Record<string, unknown>> {
    return this.post("/api/workgraph/v1/playbooks");
  }

  matchWorkGraphPlaybook(): Promise<Record<string, unknown>> {
    return this.get("/api/workgraph/v1/playbooks");
  }

  getWorkGraphMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/workgraph/v1/metrics");
  }
}
