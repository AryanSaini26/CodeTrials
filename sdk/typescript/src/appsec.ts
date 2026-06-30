// CodeTrials AppSec Digital Twin + Validation Lab SDK (TypeScript) — drive the validation loop.
//
//   import { AppSecClient } from "@codetrials/runtime";
//
//   const client = new AppSecClient({ baseUrl: "http://localhost:8090" });
//   const twin = await client.createTwin();
//   await client.discover(twin.twin_id as string);
//   const campaign = await client.createCampaign("idor");
//   const run = await client.runCampaign(campaign.campaign_id as string);
//   const proof = await client.verifyProof(run.run_id as string);
//   if (proof.verified === true) { /* validated exploit path */ }
//
// Responses carry only categories, hashes, buckets, decisions, and reason codes.

export interface AppSecOptions {
  baseUrl: string;
  token?: string;
}

export class AppSecClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: AppSecOptions) {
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

  private async get<T>(path: string): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as T;
  }

  private async post<T>(path: string, body: Record<string, unknown> = {}): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as T;
  }

  async createTwin(): Promise<Record<string, unknown>> {
    return this.post("/api/appsec-twin/v1/twins");
  }

  async listTwins(): Promise<Array<Record<string, unknown>>> {
    return this.get("/api/appsec-twin/v1/twins");
  }

  async discover(twinId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/appsec-twin/v1/twins/${twinId}/discover`);
  }

  async createCampaign(category = "idor"): Promise<Record<string, unknown>> {
    return this.post("/api/validation/v1/campaigns", { category });
  }

  async listCampaigns(): Promise<Array<Record<string, unknown>>> {
    return this.get("/api/validation/v1/campaigns");
  }

  async runCampaign(campaignId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/validation/v1/campaigns/${campaignId}/run`);
  }

  async getRun(runId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/validation/v1/runs/${runId}`);
  }

  async getExploitGraph(runId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/validation/v1/runs/${runId}/exploit-graph`);
  }

  async getProof(runId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/validation/v1/runs/${runId}/proof`);
  }

  async verifyProof(runId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/validation/v1/proofs/${runId}/verify`);
  }

  async getMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/validation/v1/metrics");
  }
}
