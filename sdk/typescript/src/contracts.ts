// CodeTrials Assurance Contracts SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/contracts/v1/*` API. Responses are source-free:
// hashes, buckets, categories, reason codes, and signatures only. No operation makes a live
// external call or changes a customer system.

export interface ContractOptions {
  baseUrl: string;
  token?: string;
}

type JsonObject = Record<string, unknown>;

export class ContractClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ContractOptions) {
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

  private async get(path: string): Promise<JsonObject> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as JsonObject;
  }

  private async post(path: string, body?: JsonObject): Promise<JsonObject> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(body ?? {}),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as JsonObject;
  }

  createContract(profile = "continuous-assurance"): Promise<JsonObject> {
    return this.post("/api/contracts/v1/contracts", { profile });
  }

  getContract(contractId = "latest"): Promise<JsonObject> {
    return this.get(`/api/contracts/v1/contracts/${contractId}`);
  }

  compileContract(contractId = "latest"): Promise<JsonObject> {
    return this.post(`/api/contracts/v1/contracts/${contractId}/compile`);
  }

  runContract(contractId = "latest"): Promise<JsonObject> {
    return this.post(`/api/contracts/v1/contracts/${contractId}/run`);
  }

  getResults(contractId = "latest"): Promise<JsonObject> {
    return this.get(`/api/contracts/v1/contracts/${contractId}/results`);
  }

  getTrend(contractId = "latest"): Promise<JsonObject> {
    return this.get(`/api/contracts/v1/contracts/${contractId}/trend`);
  }

  getExceptions(contractId = "latest"): Promise<JsonObject> {
    return this.get(`/api/contracts/v1/contracts/${contractId}/exceptions`);
  }

  getRemediation(contractId = "latest"): Promise<JsonObject> {
    return this.get(`/api/contracts/v1/contracts/${contractId}/remediation`);
  }

  getProof(contractId = "latest"): Promise<JsonObject> {
    return this.get(`/api/contracts/v1/contracts/${contractId}/proof`);
  }

  verifyProof(proof?: JsonObject): Promise<JsonObject> {
    return this.post("/api/contracts/v1/proofs/verify", proof);
  }

  getRenewal(contractId = "latest"): Promise<JsonObject> {
    return this.get(`/api/contracts/v1/contracts/${contractId}/renewal`);
  }

  getReadiness(): Promise<JsonObject> {
    return this.get("/api/contracts/v1/readiness");
  }
}
