// CodeTrials Control Tower SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/control-tower/v1/*` API. Responses are
// source-free: hashes, buckets, categories, reason codes, and signatures only.
// No operation runs a daemon, exports, opens tickets, or remediates.

export interface ControlTowerOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class ControlTowerClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ControlTowerOptions) {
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

  private async post(path: string): Promise<JsonObject> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: "{}",
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as JsonObject;
  }

  getHealth(): Promise<JsonObject> {
    return this.get("/api/control-tower/v1/health");
  }

  createSnapshot(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/snapshot/create");
  }

  compareDrift(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/drift/compare");
  }

  validateControls(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/controls/validate");
  }

  evaluateSlo(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/slo/evaluate");
  }

  prioritizeTriage(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/triage/prioritize");
  }

  mobilizeRemediation(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/remediation/mobilize");
  }

  previewAlerts(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/alerts/preview");
  }

  previewTickets(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/tickets/preview");
  }

  verifyProof(): Promise<JsonObject> {
    return this.post("/api/control-tower/v1/proof/verify");
  }

  getWeeklyDigest(): Promise<JsonObject> {
    return this.get("/api/control-tower/v1/digest/weekly");
  }

  getReport(): Promise<JsonObject> {
    return this.get("/api/control-tower/v1/report");
  }

  getReadiness(): Promise<JsonObject> {
    return this.get("/api/control-tower/v1/readiness");
  }
}
