// CodeTrials AI Release Assurance Control Plane SDK (TypeScript) — drive the release loop.
//
//   import { ReleaseClient } from "@codetrials/runtime";
//
//   const client = new ReleaseClient({ baseUrl: "http://localhost:8092" });
//   const collected = await client.collectReleaseEvidence(payload);
//   const cid = (collected.candidate as Record<string, unknown>).release_candidate_id as string;
//   await client.getReleaseRiskProfile(cid);
//   await client.generateReleasePlan(cid);
//   await client.evaluateReleaseGate(cid);
//   const attestation = await client.generateReleaseAttestation(cid);
//   const verified = await client.verifyReleaseAttestation(attestation.attestation_id as string);
//
// Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures.

export interface ReleaseOptions {
  baseUrl: string;
  token?: string;
}

export class ReleaseClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ReleaseOptions) {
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

  async collectReleaseEvidence(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/release-assurance/v1/collect", payload);
  }

  async createReleaseCandidate(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.collectReleaseEvidence(payload);
  }

  async listReleaseCandidates(): Promise<Array<Record<string, unknown>>> {
    return this.get("/api/release-assurance/v1/candidates");
  }

  async getReleaseRiskProfile(candidateId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/release-assurance/v1/candidates/${candidateId}/risk-profile`);
  }

  async generateReleasePlan(candidateId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/release-assurance/v1/candidates/${candidateId}/plan`);
  }

  async evaluateReleaseGate(candidateId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/release-assurance/v1/candidates/${candidateId}/gate`);
  }

  async generateMonitorPack(candidateId: string): Promise<Record<string, unknown>> {
    return this.generateReleasePlan(candidateId);
  }

  async generateReleaseAttestation(candidateId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/release-assurance/v1/candidates/${candidateId}/attest`);
  }

  async verifyReleaseAttestation(attestationId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/release-assurance/v1/attestations/${attestationId}/verify`);
  }

  async replayReleaseTelemetry(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/release-assurance/v1/telemetry/replay", payload);
  }

  async getReleaseOutcome(candidateId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/release-assurance/v1/outcomes/${candidateId}`);
  }

  async getReleaseMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/release-assurance/v1/metrics");
  }
}
