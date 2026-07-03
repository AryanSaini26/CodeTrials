// CodeTrials AgentOps Rollout Intelligence SDK (TypeScript).
//
// Talks to the Rollout Intelligence API. Measure adoption, retention, cost, value, risk, and policy
// compliance across repos, teams, agents, and task types; simulate rollout changes; and
// fetch/verify the rollout proof. Buckets and decisions only — no individual ranking.
//
//   import { RolloutClient } from "@codetrials/rollout";
//
//   const client = new RolloutClient({ baseUrl: "http://localhost:8099" });
//   const census = await client.buildAgentCensus();
//   const sim = await client.simulateRollout({ action: "expand_agent", agent: "claude-code" });
//   const proof = await client.getRolloutProof();
//   const { verified } = await client.verifyRolloutProof(proof);

export interface RolloutOptions {
  baseUrl: string;
  token?: string;
}

export class RolloutClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: RolloutOptions) {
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

  collectRolloutEvidence(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/rollout/v1/collect", payload);
  }

  buildAgentCensus(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/census");
  }

  getRolloutAdoption(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/adoption");
  }

  getRolloutRetention(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/retention");
  }

  getRolloutCost(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/cost");
  }

  getRolloutValue(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/value");
  }

  getRolloutRisk(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/risk");
  }

  getPolicyCompliance(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/policy-compliance");
  }

  getGovernanceGaps(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/governance-gaps");
  }

  simulateRollout(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/rollout/v1/simulate", payload);
  }

  getRolloutRecommendations(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/recommendations");
  }

  getDelegationMatrix(): Promise<Record<string, unknown>> {
    return this.get("/api/rollout/v1/recommendations");
  }

  getRolloutProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/rollout/v1/proofs/${proofId}`);
  }

  verifyRolloutProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    const proofId = (proof["proof_id"] as string) ?? "latest";
    return this.post(`/api/rollout/v1/proofs/${proofId}/verify`, proof);
  }
}
