import { assertSourceFree } from "@/lib/privacy";

export const UNDERWRITING_API_VERSION = "4.7";

export const UNDERWRITING_AREAS = [
  "submissions",
  "exposure",
  "incidents",
  "evidence",
  "appetite",
  "recommendations",
  "conditions",
  "records",
  "portfolio",
  "scenarios",
  "covenants",
  "renewals",
  "claims-evidence",
  "contributions",
  "benchmarks",
  "partner-workspaces",
  "readiness",
] as const;

export type UnderwritingArea = (typeof UNDERWRITING_AREAS)[number];

export type UnderwritingJson = Record<string, unknown>;

export interface UnderwritingClientOptions {
  baseUrl?: string;
  token?: string;
  fetchImpl?: typeof fetch;
}

export interface UnderwritingVerifierResult {
  ok: boolean;
  artifactType: string;
  summary: string;
  details: string[];
  reasonCodes: string[];
}

export class UnderwritingClient {
  private readonly baseUrl: string;
  private readonly token?: string;
  private readonly fetchImpl: typeof fetch;

  constructor(options: UnderwritingClientOptions = {}) {
    this.baseUrl = normalizeBaseUrl(options.baseUrl ?? "");
    this.token = options.token;
    this.fetchImpl = options.fetchImpl ?? globalThis.fetch;
  }

  async index(): Promise<UnderwritingJson> {
    return this.request("/api/underwriting/v1");
  }

  async readiness(): Promise<UnderwritingJson> {
    return this.request("/api/underwriting/v1/readiness");
  }

  async conformance(target = "all"): Promise<UnderwritingJson> {
    const query = new URLSearchParams({ target });
    return this.request(`/api/underwriting/v1/conformance?${query.toString()}`);
  }

  async commercialOffers(): Promise<UnderwritingJson> {
    return this.request("/api/underwriting/v1/commercial-offers");
  }

  async frontendRoutes(): Promise<UnderwritingJson> {
    return this.request("/api/underwriting/v1/frontend-routes");
  }

  async area(area: UnderwritingArea): Promise<UnderwritingJson> {
    return this.request(`/api/underwriting/v1/${area}`);
  }

  verifyArtifactPayload(payload: UnderwritingJson): UnderwritingVerifierResult {
    return verifyUnderwritingArtifactPayload(payload);
  }

  private async request(path: string): Promise<UnderwritingJson> {
    const headers = new Headers({ Accept: "application/json" });
    if (this.token) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }
    const response = await this.fetchImpl(`${this.baseUrl}${path}`, { headers });
    if (!response.ok) {
      throw new Error(`Underwriting API request failed: ${response.status}`);
    }
    const payload = (await response.json()) as UnderwritingJson;
    assertSourceFree(payload, `underwriting API response ${path}`);
    return payload;
  }
}

export function verifyUnderwritingArtifactPayload(
  payload: UnderwritingJson,
): UnderwritingVerifierResult {
  try {
    assertSourceFree(payload, "underwriting artifact payload");
  } catch {
    return result(false, "codetrials-underwriting-private-or-regulated");
  }

  const artifactType = detectUnderwritingArtifactType(payload);
  if (!artifactType) {
    return {
      ok: false,
      artifactType: "codetrials-underwriting-unknown",
      summary: "Underwriting artifact type not recognized",
      details: ["recognized source-free JSON, but no v4.7 verifier matched"],
      reasonCodes: ["UNDERWRITING_EVIDENCE_MISSING"],
    };
  }
  return result(true, artifactType);
}

export function detectUnderwritingArtifactType(payload: UnderwritingJson): string | null {
  if (hasKeys(payload, ["evidence_package_hash", "appetite_version"])) {
    return "codetrials-underwriting-evidence-record";
  }
  if (hasKeys(payload, ["manifest_hash", "evidence_graph"])) {
    return "codetrials-underwriting-evidence-package";
  }
  if (hasKeys(payload, ["exposure_profile_id", "scope_hash"])) {
    return "codetrials-underwriting-exposure-record";
  }
  if (hasKeys(payload, ["taxonomy_version", "incident_count"])) {
    return "codetrials-underwriting-incident-history-profile";
  }
  if (hasKeys(payload, ["portfolio_id", "concentration_hash"])) {
    return "codetrials-underwriting-portfolio-risk-record";
  }
  if (hasKeys(payload, ["condition_id", "receipt_hash"])) {
    return "codetrials-underwriting-covenant-change-receipt";
  }
  if (hasKeys(payload, ["package_hash", "chain_of_custody_hash"])) {
    return "codetrials-underwriting-claims-evidence-package";
  }
  if (hasKeys(payload, ["contribution_id", "payload_hash"])) {
    return "codetrials-underwriting-data-contribution";
  }
  return null;
}

function hasKeys(payload: UnderwritingJson, keys: string[]): boolean {
  return keys.every((key) => Object.hasOwn(payload, key));
}

function normalizeBaseUrl(baseUrl: string): string {
  return baseUrl.endsWith("/") ? baseUrl.slice(0, -1) : baseUrl;
}

function result(ok: boolean, artifactType: string): UnderwritingVerifierResult {
  return {
    ok,
    artifactType,
    summary: `${artifactType} ${ok ? "VERIFIED" : "FAILED"}`,
    details: ["source-free verifier; no server, secret, or private workspace required"],
    reasonCodes: ok ? ["UNDERWRITING_TECHNICAL_FACTS_ONLY"] : ["UNDERWRITING_EVIDENCE_MISSING"],
  };
}
