// CodeTrials Launch Kit SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/launch/v1/*` API. Responses contain
// source-free summaries: artifact paths, hashes, labels, buckets, states, and
// counts. Raw source, prompts, logs, diffs, repo names, URLs, emails, secrets,
// and private buyer data are rejected by the API before persistence.

export interface LaunchOptions {
  baseUrl: string;
  token?: string;
}

export class LaunchClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: LaunchOptions) {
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

  createLaunchIntake(profile = "appsec"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/intake", { profile });
  }

  scoreLaunchIntake(
    intake?: Record<string, unknown>,
    profile = "appsec",
  ): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/intake/score", { intake, profile });
  }

  generateLaunchScope(profile = "github-mcp-ci"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/scope", { profile });
  }

  generateMutualActionPlan(profile = "14-day"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/map", { profile });
  }

  generateSuccessCriteria(profile = "github-mcp-ci"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/success-criteria", { profile });
  }

  buildLaunchAssessment(): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/assessment");
  }

  generateLaunchProposal(tier = "design-partner"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/proposal", { tier });
  }

  generateLaunchEmail(persona = "appsec"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/outreach/email", { persona });
  }

  generateLaunchLinkedin(persona = "appsec"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/outreach/linkedin", { persona });
  }

  generatePilotSummary(): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/pilot-summary");
  }

  draftCaseStudy(label = "local_demo"): Promise<Record<string, unknown>> {
    return this.post("/api/launch/v1/case-study", { label });
  }

  getLaunchReadiness(): Promise<Record<string, unknown>> {
    return this.get("/api/launch/v1/readiness");
  }
}
