// CodeTrials Context Firewall SDK (TypeScript) — zero-trust context client.
//
//   import { ContextFirewallClient } from "@codetrials/runtime";
//
//   const client = new ContextFirewallClient({ baseUrl: "http://localhost:8910" });
//   await client.submitContextUnit("s1", "repo_docs", "...");
//   const result = await client.evaluateAction("s1", "enforce");
//   if (result.decision === "block") { /* refuse */ }

export interface ContextDecision {
  session_id: string;
  decision: string;
  decisions: Array<Record<string, unknown>>;
}

export interface ContextFirewallOptions {
  baseUrl: string;
  token?: string;
}

export class ContextFirewallClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ContextFirewallOptions) {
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

  private async post<T>(path: string, body: unknown): Promise<T> {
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

  submitContextUnit(
    sessionId: string,
    contextClass: string,
    content: string,
  ): Promise<Record<string, unknown>> {
    return this.post("/api/context-firewall/v1/context", {
      session_id: sessionId,
      context_class: contextClass,
      content,
    });
  }

  evaluateAction(sessionId: string, mode = "enforce"): Promise<ContextDecision> {
    return this.post<ContextDecision>("/api/context-firewall/v1/evaluate-action", {
      session_id: sessionId,
      mode,
    });
  }

  getContextGraph(sessionId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/context-firewall/v1/graph/${sessionId}`);
  }

  getInfluenceReport(actionId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/context-firewall/v1/influence/${actionId}`);
  }

  listTools(): Promise<Array<Record<string, unknown>>> {
    return this.get("/api/context-firewall/v1/tools");
  }

  verifyContextProof(sessionId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/context-firewall/v1/proofs/${sessionId}/verify`, {});
  }
}
