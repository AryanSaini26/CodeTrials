import { verifyAttestationGoldenVector, } from "./attestation-vectors.js";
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
];
export class AttestationClient {
    baseUrl;
    token;
    constructor(baseUrl = "http://127.0.0.1:8765", token) {
        this.baseUrl = baseUrl;
        this.token = token;
    }
    areas() {
        return ATTESTATION_API_AREAS;
    }
    async readiness() {
        return this.get("/api/attestation/v1/readiness");
    }
    async providerStatus() {
        return this.get("/api/attestation/v1/provider-status");
    }
    async area(name) {
        return this.get(`/api/attestation/v1/${name}`);
    }
    async verify(payload) {
        const response = await this.request("/api/attestation/v1/verification", {
            method: "POST",
            body: JSON.stringify(payload),
        });
        return response.result;
    }
    verifyGoldenFixture(vector) {
        return verifyAttestationGoldenVector(vector);
    }
    get(path) {
        return this.request(path, { method: "GET" });
    }
    async request(path, init) {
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
        return (await response.json());
    }
}
