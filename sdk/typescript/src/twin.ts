import type { TwinGoldenVector } from "./twin-vectors.js";
export { verifyTwinGoldenVector } from "./twin-vectors.js";

export const TWIN_API_AREAS = [
  "models",
  "snapshots",
  "participants",
  "transitions",
  "properties",
  "assumptions",
  "abstractions",
  "verification-runs",
  "simulations",
  "counterexamples",
  "suggestions",
  "envelopes",
  "gates",
  "traces",
  "conformance",
  "calibration",
  "readiness",
] as const;

export type TwinArea = (typeof TWIN_API_AREAS)[number];

export class TwinClient {
  constructor(
    private readonly baseUrl = "http://127.0.0.1:8765",
    private readonly token?: string,
  ) {}

  areas(): readonly TwinArea[] {
    return TWIN_API_AREAS;
  }

  readiness(): Promise<Record<string, unknown>> {
    return this.get("/api/twin/v1/readiness");
  }

  area(name: TwinArea): Promise<Record<string, unknown>> {
    return this.get(`/api/twin/v1/${name}`);
  }

  verify(
    area: TwinArea,
    payload: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    return this.request(`/api/twin/v1/${area}`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  pilotAppliance(): Promise<Record<string, unknown>> {
    return this.get("/api/twin/v1/pilot-appliance");
  }

  commercialOffer(): Promise<Record<string, unknown>> {
    return this.get("/api/twin/v1/commercial-offer");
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
    if (init.body !== undefined) headers.set("Content-Type", "application/json");
    if (this.token !== undefined) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }
    const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
    if (!response.ok) {
      throw new Error(`CodeTrials Twin API returned ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }
}

export type { TwinGoldenVector };
