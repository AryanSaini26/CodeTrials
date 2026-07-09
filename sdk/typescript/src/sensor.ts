// CodeTrials Agent Telemetry Sensor Runtime SDK (TypeScript).
//
// Drive the source-free sensor pipeline against a local/self-hosted CodeTrials Sensor API: export
// the telemetry schema, ingest GitHub/MCP/CI/local-agent events, normalize, check privacy, store,
// export, replay, feed downstream systems, and fetch/verify the proof.
//
//   import { SensorClient } from "@codetrials/sensor";
//
//   const client = new SensorClient({ baseUrl: "http://localhost:8080" });
//   await client.initSensor();
//   const schema = await client.exportSensorSchema();
//
// Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures — never
// source code, prompts, diffs, logs, or secrets. All operations are local/fixture-based.

export interface SensorOptions {
  baseUrl: string;
  token?: string;
}

export class SensorClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: SensorOptions) {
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
      throw new Error(`sensor API error ${response.status}`);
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
      throw new Error(`sensor API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  initSensor(): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/init");
  }

  getSensorStatus(): Promise<Record<string, unknown>> {
    return this.get("/api/sensor/v1/status");
  }

  exportSensorSchema(): Promise<Record<string, unknown>> {
    return this.get("/api/sensor/v1/schema");
  }

  validateSensorSchema(): Promise<Record<string, unknown>> {
    return this.get("/api/sensor/v1/schema");
  }

  ingestSensorGithubEvent(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/github/events", payload);
  }

  ingestSensorMcpEvent(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/mcp/events", payload);
  }

  ingestSensorCiEvent(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/ci/events", payload);
  }

  ingestSensorLocalAgentEvent(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/local-agent/events", payload);
  }

  normalizeSensorTelemetry(sources: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/normalize", { sources });
  }

  checkSensorPrivacy(events: Record<string, unknown>[]): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/privacy/check", { events });
  }

  storeSensorEvents(events: Record<string, unknown>[]): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/store", { events });
  }

  exportSensorEvents(
    events: Record<string, unknown>[],
    format = "jsonl",
  ): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/export", { events, format });
  }

  replaySensorEvents(
    events: Record<string, unknown>[],
    target?: string,
  ): Promise<Record<string, unknown>> {
    const payload: Record<string, unknown> = { events };
    if (target) {
      payload["target"] = target;
    }
    return this.post("/api/sensor/v1/replay", payload);
  }

  feedSensorTarget(
    target: string,
    events: Record<string, unknown>[],
  ): Promise<Record<string, unknown>> {
    return this.post(`/api/sensor/v1/feed/${target}`, { events });
  }

  getSensorProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/sensor/v1/proofs/${proofId}`);
  }

  verifySensorProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/sensor/v1/proofs/latest/verify", proof);
  }

  getSensorMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/sensor/v1/metrics");
  }
}
