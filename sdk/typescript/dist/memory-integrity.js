export const MEMORY_INTEGRITY_API_AREAS = [
    "objects", "origins", "provenance", "authority", "temporal-validity",
    "causal-state", "writes", "retrieval", "context-packs", "transactions",
    "sharing", "monitoring", "repair", "forgetting", "influence", "backends",
    "benchmarks", "readiness",
];
/** HTTP client matching the source-free Python v5.1 Memory Integrity API. */
export class MemoryIntegrityClient {
    baseUrl;
    token;
    constructor(baseUrl = "http://127.0.0.1:8765", token) {
        this.baseUrl = baseUrl;
        this.token = token;
    }
    areas() { return MEMORY_INTEGRITY_API_AREAS; }
    readiness() { return this.get("/api/memory/v1/readiness"); }
    area(name) {
        return this.get(`/api/memory/v1/${name}`);
    }
    verify(name, payload) {
        return this.request(`/api/memory/v1/${name}`, { method: "POST", body: JSON.stringify(payload) });
    }
    pilotAppliance() { return this.get("/api/memory/v1/pilot-appliance"); }
    commercialOffer() { return this.get("/api/memory/v1/commercial-offer"); }
    get(path) { return this.request(path, { method: "GET" }); }
    async request(path, init) {
        const headers = new Headers(init.headers);
        headers.set("Accept", "application/json");
        if (init.body !== undefined)
            headers.set("Content-Type", "application/json");
        if (this.token !== undefined)
            headers.set("Authorization", `Bearer ${this.token}`);
        const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
        if (!response.ok)
            throw new Error(`CodeTrials Memory Integrity API returned ${response.status}`);
        return (await response.json());
    }
}
