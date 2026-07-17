// CodeTrials Signal Exchange SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/signals/v1/*` API. Responses are source-free: hashes,
// buckets, categories, reason codes, and signature status only — never raw tokens, endpoint URLs,
// or secrets. No operation makes a live external call or changes a customer system.

export interface SignalOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class SignalClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: SignalOptions) {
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

  health(): Promise<JsonObject> {
    return this.get("/api/signals/v1/health");
  }

  transmitter(): Promise<JsonObject> {
    return this.get("/api/signals/v1/transmitter");
  }

  eventTypes(): Promise<JsonObject> {
    return this.get("/api/signals/v1/events");
  }

  verifyEvent(token: string, publicKeyHex: string, issuer: string, audience: string, nowEpoch: number): Promise<JsonObject> {
    return this.post("/api/signals/v1/events/verify", {
      token,
      public_key_hex: publicKeyHex,
      issuer,
      audience,
      now_epoch: nowEpoch,
    });
  }

  applyReceiver(scenario = "evidence-degrades-after-admission"): Promise<JsonObject> {
    return this.post("/api/signals/v1/receiver/apply", { scenario });
  }

  reports(): Promise<JsonObject> {
    return this.get("/api/signals/v1/reports");
  }

  readiness(): Promise<JsonObject> {
    return this.get("/api/signals/v1/readiness");
  }
}
