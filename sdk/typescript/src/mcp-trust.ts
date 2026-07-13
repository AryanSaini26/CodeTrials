// CodeTrials MCP Trust Fabric SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/mcp-trust/v1/*` API. Responses are
// source-free: hashes, buckets, categories, proof status, artifact names, and
// reason codes only.

export interface McpTrustOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class McpTrustClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: McpTrustOptions) {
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
    return this.get("/api/mcp-trust/v1/health");
  }

  getReport(): Promise<JsonObject> {
    return this.get("/api/mcp-trust/v1/report");
  }

  getLatest(artifactName: string): Promise<JsonObject> {
    return this.get(`/api/mcp-trust/v1/latest/${encodeURIComponent(artifactName)}`);
  }

  buildFeed(target: "gateway" | "change" | "trust" | "live" | "adr"): Promise<JsonObject> {
    return this.post(`/api/mcp-trust/v1/feeds/${target}`);
  }

  verifyProof(): Promise<JsonObject> {
    return this.get("/api/mcp-trust/v1/proof/verify");
  }
}
