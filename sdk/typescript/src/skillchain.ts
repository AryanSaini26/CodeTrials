// CodeTrials Verified Agent Skillchain SDK (TypeScript).
//
// Drive the Skillchain flow against a local/self-hosted Skillchain API: create/list/show packages,
// run conformance/scan/compatibility/sandbox, sign/verify, publish to a registry, plan installs,
// verify install proofs, list/create advisories, and fetch metrics.
//
//   import { SkillchainClient } from "@codetrials/skillchain";
//
//   const client = new SkillchainClient({ baseUrl: "http://localhost:8099" });
//   const conformance = await client.checkSkillchainConformance();
//   const metrics = await client.getSkillchainMetrics();
//
// Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
// operations are local/fixture-based; there are no real network installs.

export interface SkillchainOptions {
  baseUrl: string;
  token?: string;
}

export class SkillchainClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: SkillchainOptions) {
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

  createSkillchainPackage(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/skillchain/v1/packages", payload);
  }

  inspectSkillchainPackage(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/skillchain/v1/packages/${packageId}`);
  }

  checkSkillchainConformance(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/conformance`);
  }

  inferSkillchainPermissions(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/scan`);
  }

  generateSkillBom(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/conformance`);
  }

  scanSkillchainPackage(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/scan`);
  }

  checkSkillchainCompatibility(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/compatibility`);
  }

  validateSkillchainSandbox(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/sandbox`);
  }

  signSkillchainPackage(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/sign`);
  }

  verifySkillchainPackage(packageId = "latest"): Promise<Record<string, unknown>> {
    return this.post(`/api/skillchain/v1/packages/${packageId}/verify`);
  }

  publishSkillchainPackage(): Promise<Record<string, unknown>> {
    return this.post("/api/skillchain/v1/registry/publish");
  }

  planSkillchainInstall(): Promise<Record<string, unknown>> {
    return this.post("/api/skillchain/v1/install-plan");
  }

  verifySkillchainInstallProof(
    proof: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    return this.post("/api/skillchain/v1/install-proof/verify", proof);
  }

  createSkillchainAdvisory(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/skillchain/v1/advisories", payload);
  }

  getSkillchainMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/skillchain/v1/metrics");
  }
}
