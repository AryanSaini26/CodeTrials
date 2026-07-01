// CodeTrials AI Change Incident Forensics SDK (TypeScript) — drive the local incident loop.
//
//   import { IncidentClient } from "@codetrials/runtime";
//
//   const client = new IncidentClient({ baseUrl: "http://localhost:8765" });
//   const ingested = await client.ingestIncident(signalPayload);
//   const incidentId = (ingested.incident as Record<string, unknown>).incident_id as string;
//   await client.linkIncidentToRelease(incidentId, releasePayload);
//   await client.buildIncidentTimeline(incidentId);
//   await client.buildCausalGraph(incidentId);
//   await client.analyzeAIChangeAttribution(incidentId);
//   await client.generateRecoveryPlan(incidentId);
//   await client.generatePostmortem(incidentId);
//   const proof = await client.getIncidentProof(incidentId);
//   await client.verifyIncidentProof((proof.proof as Record<string, unknown>).proof_id as string);
//
// Responses are API-redacted and public-safe.

export interface IncidentOptions {
  baseUrl: string;
  token?: string;
}

export class IncidentClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: IncidentOptions) {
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

  async ingestIncident(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/incidents/v1/ingest", payload);
  }

  async listIncidents(): Promise<Array<Record<string, unknown>>> {
    const response = await this.get<Record<string, unknown>>("/api/incidents/v1/incidents");
    return (response.incidents ?? []) as Array<Record<string, unknown>>;
  }

  async getIncident(incidentId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/incidents/v1/incidents/${incidentId}`);
  }

  async linkIncidentToRelease(
    incidentId: string,
    release: Record<string, unknown> | Array<Record<string, unknown>>,
  ): Promise<Record<string, unknown>> {
    const payload = Array.isArray(release) ? { releases: release } : { release };
    return this.post(`/api/incidents/v1/incidents/${incidentId}/link-release`, payload);
  }

  async buildIncidentTimeline(incidentId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/incidents/v1/incidents/${incidentId}/timeline`);
  }

  async buildCausalGraph(incidentId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/incidents/v1/incidents/${incidentId}/causal-graph`);
  }

  async analyzeAIChangeAttribution(incidentId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/incidents/v1/incidents/${incidentId}/attribution`);
  }

  async generateRecoveryPlan(incidentId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/incidents/v1/incidents/${incidentId}/recovery-plan`);
  }

  async generatePostmortem(incidentId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/incidents/v1/incidents/${incidentId}/postmortem`);
  }

  async getIncidentProof(incidentId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/incidents/v1/incidents/${incidentId}/proof`);
  }

  async verifyIncidentProof(proofId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/incidents/v1/proofs/${proofId}/verify`);
  }

  async getIncidentMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/incidents/v1/metrics");
  }
}
