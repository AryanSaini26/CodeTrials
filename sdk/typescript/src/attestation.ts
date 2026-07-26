import {
  type AttestationGoldenVector,
  verifyAttestationGoldenVector,
} from "./attestation-vectors.js";

export const ATTESTATION_API_AREAS = [
  "manifests",
  "provenance",
  "references",
  "endorsements",
  "evidence",
  "verification",
  "results",
  "workload-identity",
  "secret-release",
  "receipts",
  "monitoring",
  "provider-status",
  "readiness",
] as const;

export type AttestationArea = (typeof ATTESTATION_API_AREAS)[number];

export interface AttestationVerifierResult {
  ok: boolean;
  artifact_type: string;
  summary: string;
  details: string[];
}

export class AttestationClient {
  constructor(
    private readonly baseUrl = "http://127.0.0.1:8765",
    private readonly token?: string,
  ) {}

  areas(): readonly AttestationArea[] {
    return ATTESTATION_API_AREAS;
  }

  async readiness(): Promise<Record<string, unknown>> {
    return this.get("/api/attestation/v1/readiness");
  }

  async providerStatus(): Promise<Record<string, unknown>> {
    return this.get("/api/attestation/v1/provider-status");
  }

  async area(name: AttestationArea): Promise<Record<string, unknown>> {
    return this.get(`/api/attestation/v1/${name}`);
  }

  async verify(payload: Record<string, unknown>): Promise<AttestationVerifierResult> {
    const response = await this.request("/api/attestation/v1/verification", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return response.result as AttestationVerifierResult;
  }

  verifyGoldenFixture(vector: AttestationGoldenVector): Promise<boolean> {
    return verifyAttestationGoldenVector(vector);
  }

  private get(path: string): Promise<Record<string, unknown>> {
    return this.request(path, { method: "GET" });
  }

  private async request(
    path: string,
    init: RequestInit,
  ): Promise<Record<string, unknown>> {
    const headers = new Headers(init.headers);
    headers.set("Accept", "application/json");
    if (init.body !== undefined) {
      headers.set("Content-Type", "application/json");
    }
    if (this.token !== undefined) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }
    const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
    if (!response.ok) {
      throw new Error(`CodeTrials attestation API returned ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }
}

export type { AttestationGoldenVector };
