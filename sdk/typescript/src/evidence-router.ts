// CodeTrials Evidence Router SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/evidence-router/v1/*` API. Responses are
// source-free: hashes, buckets, categories, reason codes, and signatures only.
// No operation sends a real event, opens a ticket, makes a live external call, or remediates.

export interface EvidenceRouterOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class EvidenceRouterClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: EvidenceRouterOptions) {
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

  normalizeFinding(raw?: JsonObject): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/finding/normalize", raw);
  }

  linkEvidence(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/evidence/link");
  }

  decideRoute(profile = "slack-security"): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/route/decide", { profile });
  }

  normalizeOcsf(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/normalize/ocsf");
  }

  normalizeEcs(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/normalize/ecs");
  }

  previewSlack(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/preview/slack");
  }

  previewJira(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/preview/jira");
  }

  previewLinear(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/preview/linear");
  }

  previewGithub(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/preview/github");
  }

  previewPagerduty(): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/preview/pagerduty");
  }

  previewSiem(kind = "splunk"): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/preview/siem", { kind });
  }

  verifyExportProof(proof?: JsonObject): Promise<JsonObject> {
    return this.post("/api/evidence-router/v1/export-proof/verify", proof);
  }

  getHealth(): Promise<JsonObject> {
    return this.get("/api/evidence-router/v1/health");
  }

  generateReport(): Promise<JsonObject> {
    return this.get("/api/evidence-router/v1/report");
  }

  getReadiness(): Promise<JsonObject> {
    return this.get("/api/evidence-router/v1/readiness");
  }
}
