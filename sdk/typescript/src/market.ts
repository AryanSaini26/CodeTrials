// CodeTrials Public Launch Surface SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/market/v1/*` API. Responses contain
// source-free summaries: artifact paths, hashes, labels, states, counts, and
// category buckets. Artifact bodies and private buyer data are omitted.

export interface MarketOptions {
  baseUrl: string;
  token?: string;
}

export class MarketClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: MarketOptions) {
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

  private async get(path: string): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  private async post(
    path: string,
    payload?: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(payload ?? {}),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  generateMarketPositioning(
    offer = "ai-coding-agent-security-assessment",
  ): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/positioning", { offer });
  }

  generateLandingPage(profile = "security-platform"): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/landing-page", { profile });
  }

  generateDemoSite(
    scenario = "ai-coding-agent-security-assessment",
  ): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/demo-site", { scenario });
  }

  generateReportGallery(source = ".codetrials"): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/report-gallery", { source });
  }

  generateDemoRequestSchema(): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/demo-request/schema");
  }

  initMarketPipeline(): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/pipeline", {
      add_sample_lead: false,
      reset: true,
    });
  }

  addMarketLead(
    persona = "appsec",
    stage = "discovery",
    source = "warm_intro",
  ): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/pipeline", {
      persona,
      reset: false,
      source,
      stage,
    });
  }

  moveMarketLead(leadId: string, stage: string): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/pipeline", {
      lead_id: leadId,
      reset: false,
      stage,
    });
  }

  generateSalesCallPlan(persona = "appsec"): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/sales-call/plan", { persona });
  }

  generatePilotConversionPlan(): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/pilot-conversion/plan");
  }

  validatePublicAssets(path = "site"): Promise<Record<string, unknown>> {
    return this.post("/api/market/v1/validate-public-assets", { path });
  }

  getMarketReadiness(): Promise<Record<string, unknown>> {
    return this.get("/api/market/v1/readiness");
  }
}
