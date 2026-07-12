// CodeTrials Live GitHub + CI Pilot Bridge SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/live/v1/*` API. Responses are source-free:
// states, hashes, categories, buckets, recommendations, proof status, markdown,
// and generated workflow text only. No live GitHub calls are made by this SDK.

export interface LiveOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class LiveClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: LiveOptions) {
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

  private async post(path: string, payload?: JsonObject): Promise<JsonObject> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(payload ?? {}),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as JsonObject;
  }

  normalizeWebhookFixture(fixture: JsonObject): Promise<JsonObject> {
    return this.post("/api/live/v1/webhook/normalize", fixture);
  }

  runLiveAssurance(event?: JsonObject, scanner?: JsonObject): Promise<JsonObject> {
    const payload: JsonObject = {};
    if (event) {
      payload.event = event;
    }
    if (scanner) {
      payload.scanner = scanner;
    }
    return this.post("/api/live/v1/assurance/run", payload);
  }

  previewCheck(assurance?: JsonObject): Promise<JsonObject> {
    return this.post(
      "/api/live/v1/checks/preview",
      assurance ? { assurance } : {},
    );
  }

  previewPrComment(assurance?: JsonObject): Promise<JsonObject> {
    return this.post(
      "/api/live/v1/comments/preview",
      assurance ? { assurance } : {},
    );
  }

  getLiveHealth(): Promise<JsonObject> {
    return this.get("/api/live/v1/health");
  }

  getLiveReadiness(): Promise<JsonObject> {
    return this.get("/api/live/v1/readiness");
  }

  generateCiWorkflow(mode = "observe-only"): Promise<JsonObject> {
    return this.post("/api/live/v1/ci/workflow/generate", { mode });
  }
}
