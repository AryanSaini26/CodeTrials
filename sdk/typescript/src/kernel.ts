// CodeTrials Agent Execution Kernel SDK (TypeScript) — isolated execution client.
//
//   import { KernelClient } from "@codetrials/runtime";
//
//   const client = new KernelClient({ baseUrl: "http://localhost:8920" });
//   const cell = await client.createExecutionCell({ backend: "hardened-container" });
//   const result = await client.runInCell(cell.cell_id, "python -m pytest");
//   if (result.decision === "block") { /* contained */ }

export interface KernelOptions {
  baseUrl: string;
  token?: string;
}

export interface ExecutionCell {
  cell_id: string;
  backend: string;
  status: string;
  [key: string]: unknown;
}

export interface RunResult {
  decision: string;
  [key: string]: unknown;
}

export interface CreateCellOptions {
  backend?: string;
  riskTolerance?: string;
  intent?: string;
  session?: string;
}

export class KernelClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: KernelOptions) {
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

  private async post<T>(path: string, body: Record<string, unknown>): Promise<T> {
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

  async listBackends(): Promise<Array<Record<string, unknown>>> {
    return this.get("/api/kernel/v1/backends");
  }

  async createExecutionCell(options: CreateCellOptions = {}): Promise<ExecutionCell> {
    return this.post("/api/kernel/v1/cells", {
      backend: options.backend ?? "local-sim",
      risk_tolerance: options.riskTolerance ?? "startup",
      intent: options.intent ?? "",
      session: options.session ?? "adhoc",
    });
  }

  async runInCell(cellId: string, command: string, intent = ""): Promise<RunResult> {
    return this.post(`/api/kernel/v1/cells/${cellId}/run`, { command, intent });
  }

  async snapshotCell(cellId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/kernel/v1/cells/${cellId}/snapshot`, {});
  }

  async rollbackCell(cellId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/kernel/v1/cells/${cellId}/rollback`, {});
  }

  async getKernelEvents(cellId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/kernel/v1/executions/${cellId}/events`);
  }

  async getKernelProof(cellId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/kernel/v1/executions/${cellId}/proof`);
  }

  verifyKernelProof(proof: Record<string, unknown>): boolean {
    return proof["verified"] === true;
  }

  async replayExecution(cellId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/kernel/v1/executions/${cellId}/replay`, {});
  }
}
