// CodeTrials AuditOps SDK (TypeScript).
// Source-free local/self-hosted client for v4.6 technical testing workflows.

export interface AuditOpsOptions {
  baseUrl: string;
  token?: string;
}

export class AuditOpsClient {
  private readonly baseUrl: string;
  private readonly token?: string;

  constructor(options: AuditOpsOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.token = options.token;
  }

  private headers(): Record<string, string> {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (this.token !== undefined) headers.Authorization = `Bearer ${this.token}`;
    return headers;
  }

  private async get(path: string): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) throw new Error(`auditops API error ${response.status}`);
    return (await response.json()) as Record<string, unknown>;
  }

  summary(): Promise<Record<string, unknown>> {
    return this.get("/api/auditops/v1");
  }

  area(name: string): Promise<Record<string, unknown>> {
    return this.get(`/api/auditops/v1/${encodeURIComponent(name)}`);
  }

  async commercialOffers(): Promise<Record<string, unknown>[]> {
    const summary = await this.summary();
    return (summary.commercial_offers ?? []) as Record<string, unknown>[];
  }

  async frontendRoutes(): Promise<Record<string, unknown>[]> {
    const summary = await this.summary();
    return (summary.frontend_routes ?? []) as Record<string, unknown>[];
  }
}
