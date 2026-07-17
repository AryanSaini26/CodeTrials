// CodeTrials Agent Trust Exchange SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/exchange/v1/*` API. Responses are source-free:
// hashes, buckets, categories, reason codes, and signatures only. No operation issues a real
// credential, makes a live external call, or changes a customer system.

export interface ExchangeOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class ExchangeClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ExchangeOptions) {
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

  // Admission decisions and reason codes.
  getReasons(): Promise<JsonObject> {
    return this.get("/api/exchange/v1/reasons");
  }

  // The bundled source-free north-star admission demo.
  getDemo(): Promise<JsonObject> {
    return this.get("/api/exchange/v1/demo");
  }

  // The adversarial attack suite; every case must be blocked.
  getAttackSuite(): Promise<JsonObject> {
    return this.get("/api/exchange/v1/attack-suite");
  }

  // Independently verify a receipt, permit, trust bundle, or assurance proof.
  verify(artifact: JsonObject): Promise<JsonObject> {
    return this.post("/api/exchange/v1/verify", artifact);
  }
}

// CodeTrials Agent Trust Exchange v2 SDK (TypeScript).
//
// Talks to the public-key `/api/exchange/v2/*` surface. Responses are source-free. Signature
// verification is performed server-side by the API (browser-safe boundary); local Ed25519
// verification lives in the Python CLI / codetrials-verify.
export class ExchangeV2Client {
  private baseUrl: string;
  private token?: string;

  constructor(options: ExchangeOptions) {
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
    return this.get("/api/exchange/v2/health");
  }

  issuer(): Promise<JsonObject> {
    return this.get("/api/exchange/v2/issuer");
  }

  verifyPassport(envelope: JsonObject, publicKeyHex: string): Promise<JsonObject> {
    return this.post("/api/exchange/v2/passports/verify", {
      envelope,
      public_key_hex: publicKeyHex,
    });
  }

  verifyReceipt(envelope: JsonObject, publicKeyHex: string): Promise<JsonObject> {
    return this.post("/api/exchange/v2/receipts/verify", {
      envelope,
      public_key_hex: publicKeyHex,
    });
  }

  evaluateAdmission(): Promise<JsonObject> {
    return this.post("/api/exchange/v2/admission/evaluate", {});
  }

  pilotStatus(): Promise<JsonObject> {
    return this.get("/api/exchange/v2/pilot/status");
  }

  metrics(): Promise<JsonObject> {
    return this.get("/api/exchange/v2/metrics");
  }
}
