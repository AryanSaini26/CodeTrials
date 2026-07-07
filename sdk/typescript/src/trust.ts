// CodeTrials Agent Trust Center SDK (TypeScript).
//
// Drive the Trust Center flow against a local/self-hosted CodeTrials Trust API: index evidence,
// build the governance inventory, evaluate controls, map frameworks, score trust, analyze gaps,
// generate and answer questionnaires, generate the Trust Center, and fetch/verify the proof.
//
//   import { TrustClient } from "@codetrials/trust";
//
//   const client = new TrustClient({ baseUrl: "http://localhost:8080" });
//   await client.indexTrustEvidence();
//   await client.buildTrustInventory();
//   const score = await client.getTrustScore();
//
// Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
// operations are local/fixture-based; there is no network access and no compliance/certification
// claim.

export interface TrustOptions {
  baseUrl: string;
  token?: string;
}

export class TrustClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: TrustOptions) {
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
      throw new Error(`trust API error ${response.status}`);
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
      throw new Error(`trust API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  indexTrustEvidence(): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/evidence/index");
  }

  verifyTrustEvidenceIndex(): Promise<Record<string, unknown>> {
    return this.get("/api/trust/v1/evidence");
  }

  buildTrustInventory(): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/inventory/build");
  }

  evaluateTrustControls(): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/controls/evaluate");
  }

  mapTrustFramework(framework = "iso-42001"): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/frameworks/map", { framework });
  }

  getTrustScore(): Promise<Record<string, unknown>> {
    return this.get("/api/trust/v1/score");
  }

  analyzeTrustGaps(): Promise<Record<string, unknown>> {
    return this.get("/api/trust/v1/gaps");
  }

  generateTrustRoadmap(): Promise<Record<string, unknown>> {
    return this.get("/api/trust/v1/gaps");
  }

  generateTrustQuestionnaire(profile = "customer-security-review"): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/questionnaire", { profile });
  }

  answerTrustQuestionnaire(profile = "customer-security-review"): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/questionnaire", { profile });
  }

  generateTrustCenter(): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/center");
  }

  generateTrustAuditPackage(): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/center");
  }

  getTrustProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/trust/v1/proofs/${proofId}`);
  }

  verifyTrustProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/trust/v1/proofs/latest/verify", proof);
  }

  getTrustMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/trust/v1/metrics");
  }
}
