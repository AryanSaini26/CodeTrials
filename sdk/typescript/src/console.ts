// CodeTrials Unified Console SDK (TypeScript).
//
// Drive the unified console against a local/self-hosted CodeTrials Console API: build and validate
// the console state, read setup/sessions/incidents/trust/evidence slices, verify linked proofs, and
// fetch recommended actions.
//
//   import { ConsoleClient } from "@codetrials/console";
//
//   const client = new ConsoleClient({ baseUrl: "http://localhost:8080" });
//   await client.buildConsoleState();
//   const setup = await client.getConsoleSetup();
//
// Responses carry only categories, buckets, hashes, reason codes, and signatures. All operations
// are local/fixture-based.

export interface ConsoleOptions {
  baseUrl: string;
  token?: string;
}

export class ConsoleClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ConsoleOptions) {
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
      throw new Error(`console API error ${response.status}`);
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
      throw new Error(`console API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  initConsole(): Promise<Record<string, unknown>> {
    return this.post("/api/console/v1/state/build");
  }

  buildConsoleState(): Promise<Record<string, unknown>> {
    return this.post("/api/console/v1/state/build");
  }

  validateConsoleState(state?: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/console/v1/state/validate", state ?? {});
  }

  getConsoleSetup(): Promise<Record<string, unknown>> {
    return this.get("/api/console/v1/setup");
  }

  listConsoleSessions(): Promise<Record<string, unknown>> {
    return this.get("/api/console/v1/sessions");
  }

  getConsoleSession(sessionId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/console/v1/sessions/${sessionId}`);
  }

  listConsoleIncidents(): Promise<Record<string, unknown>> {
    return this.get("/api/console/v1/incidents");
  }

  getConsoleIncident(incidentId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/console/v1/incidents/${incidentId}`);
  }

  getConsoleTrust(): Promise<Record<string, unknown>> {
    return this.get("/api/console/v1/trust");
  }

  getConsoleEvidence(): Promise<Record<string, unknown>> {
    return this.get("/api/console/v1/evidence");
  }

  verifyConsoleLinkedProofs(): Promise<Record<string, unknown>> {
    return this.post("/api/console/v1/proofs/verify-linked");
  }

  getConsoleRecommendedActions(): Promise<Record<string, unknown>> {
    return this.get("/api/console/v1/recommended-actions");
  }
}
