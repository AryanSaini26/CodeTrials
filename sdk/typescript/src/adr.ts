// CodeTrials Agent Detection & Response SDK (TypeScript).
//
// Drive the ADR flow against a local/self-hosted CodeTrials ADR API: ingest telemetry, build
// sessions, list/run detections, correlate, list incidents, score risk, investigate, plan and run
// response, and fetch/verify the proof.
//
//   import { AdrClient } from "@codetrials/adr";
//
//   const client = new AdrClient({ baseUrl: "http://localhost:8080" });
//   await client.ingestAdrTelemetry();
//   await client.buildAdrSessions();
//   await client.runAdrDetections();
//   const incidents = await client.listAdrIncidents();
//
// Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
// operations are local/fixture-based; there is no real enforcement and no real network access.

export interface AdrOptions {
  baseUrl: string;
  token?: string;
}

export class AdrClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: AdrOptions) {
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
      throw new Error(`adr API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  private async post<T>(path: string, payload?: Record<string, unknown>): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(payload ?? {}),
    });
    if (!response.ok) {
      throw new Error(`adr API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  ingestAdrTelemetry(): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/ingest");
  }

  buildAdrSessions(): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/sessions/build");
  }

  listAdrSessions(): Promise<Record<string, unknown>> {
    return this.get("/api/adr/v1/sessions");
  }

  getAdrSession(sessionId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/adr/v1/sessions/${sessionId}`);
  }

  listAdrDetections(): Promise<Record<string, unknown>> {
    return this.get("/api/adr/v1/detections");
  }

  runAdrDetections(profile = "github-mcp-ci"): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/detect", { profile });
  }

  correlateAdrDetections(): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/correlate");
  }

  listAdrIncidents(): Promise<Record<string, unknown>> {
    return this.get("/api/adr/v1/incidents");
  }

  getAdrIncident(incidentId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/adr/v1/incidents/${incidentId}`);
  }

  scoreAdrRisk(): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/score");
  }

  investigateAdrIncident(incidentId = "incident_001"): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/investigate", { incident_id: incidentId });
  }

  planAdrResponse(incidentId = "incident_001"): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/response-plan", { incident_id: incidentId });
  }

  runAdrResponse(incidentId = "incident_001", confirm = false): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/respond", { incident_id: incidentId, confirm });
  }

  getAdrProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/adr/v1/proofs/${proofId}`);
  }

  verifyAdrProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/adr/v1/proofs/latest/verify", proof);
  }

  getAdrMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/adr/v1/metrics");
  }
}
