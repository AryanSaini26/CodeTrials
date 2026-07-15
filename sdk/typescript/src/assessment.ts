// CodeTrials Assessment SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/assessment/v1/*` API. Responses are source-free:
// hashes, buckets, categories, reason codes, and signatures only. No operation makes a live
// external call, opens a ticket, auto-remediates, or runs Docker.

export interface AssessmentOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class AssessmentClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: AssessmentOptions) {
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

  private async get(path: string): Promise<JsonObject> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as JsonObject;
  }

  private async post(path: string, body?: JsonObject): Promise<JsonObject> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(body ?? {}),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as JsonObject;
  }

  validateScope(scope?: JsonObject): Promise<JsonObject> {
    return this.post("/api/assessment/v1/scope/validate", scope);
  }

  buildConnectionPlan(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/connect/plan");
  }

  runConnectionDoctor(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/connect/doctor");
  }

  runAssessment(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/run");
  }

  collectFindings(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/findings/collect");
  }

  reviewFinding(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/findings/review");
  }

  buildRemediationRoadmap(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/remediation/roadmap");
  }

  buildEvidencePackage(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/evidence/package");
  }

  generateAssessmentProof(): Promise<JsonObject> {
    return this.post("/api/assessment/v1/evidence/package");
  }

  verifyAssessmentProof(proof?: JsonObject): Promise<JsonObject> {
    return this.post("/api/assessment/v1/proof/verify", proof);
  }

  generateReport(): Promise<JsonObject> {
    return this.get("/api/assessment/v1/report");
  }

  generateSecurityReviewPackage(): Promise<JsonObject> {
    return this.get("/api/assessment/v1/security-review-package");
  }

  generateSuccessSummary(): Promise<JsonObject> {
    return this.get("/api/assessment/v1/success-summary");
  }

  getReadiness(): Promise<JsonObject> {
    return this.get("/api/assessment/v1/readiness");
  }
}
