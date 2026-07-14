// CodeTrials Agentic Exposure Management SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/exposure/v1/*` API. Responses are
// source-free: hashes, buckets, categories, reason codes, and signatures only.
// No operation scans real clouds/networks or changes real systems.

export interface ExposureOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class ExposureClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ExposureOptions) {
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
    return this.get("/api/exposure/v1/health");
  }

  buildGraph(): Promise<JsonObject> {
    return this.post("/api/exposure/v1/graph/build");
  }

  enumeratePaths(): Promise<JsonObject> {
    return this.post("/api/exposure/v1/paths/enumerate");
  }

  simulateBlastRadius(scenario = "compromised-agent"): Promise<JsonObject> {
    return this.post(
      `/api/exposure/v1/blast-radius/simulate?scenario=${encodeURIComponent(scenario)}`,
    );
  }

  findChokepoints(): Promise<JsonObject> {
    return this.post("/api/exposure/v1/chokepoints/find");
  }

  runPolicySimulation(): Promise<JsonObject> {
    return this.post("/api/exposure/v1/policy-simulator/run");
  }

  buildScorecard(): Promise<JsonObject> {
    return this.post("/api/exposure/v1/scorecard/build");
  }

  planRemediation(): Promise<JsonObject> {
    return this.post("/api/exposure/v1/remediation/plan");
  }

  verifyProof(): Promise<JsonObject> {
    return this.post("/api/exposure/v1/proof/verify");
  }

  getReport(): Promise<JsonObject> {
    return this.get("/api/exposure/v1/report");
  }

  getReadiness(): Promise<JsonObject> {
    return this.get("/api/exposure/v1/readiness");
  }
}
