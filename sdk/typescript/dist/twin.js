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
];
export class TwinClient {
    baseUrl;
    token;
    constructor(baseUrl = "http://127.0.0.1:8765", token) {
        this.baseUrl = baseUrl;
        this.token = token;
    }
    areas() {
        return TWIN_API_AREAS;
    }
    readiness() {
        return this.get("/api/twin/v1/readiness");
    }
    area(name) {
        return this.get(`/api/twin/v1/${name}`);
    }
    verify(area, payload) {
        return this.request(`/api/twin/v1/${area}`, {
            method: "POST",
            body: JSON.stringify(payload),
        });
    }
    pilotAppliance() {
        return this.get("/api/twin/v1/pilot-appliance");
    }
    commercialOffer() {
        return this.get("/api/twin/v1/commercial-offer");
    }
    get(path) {
        return this.request(path, { method: "GET" });
    }
    async request(path, init) {
        const headers = new Headers(init.headers);
        headers.set("Accept", "application/json");
        if (init.body !== undefined)
            headers.set("Content-Type", "application/json");
        if (this.token !== undefined) {
            headers.set("Authorization", `Bearer ${this.token}`);
        }
        const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
        if (!response.ok) {
            throw new Error(`CodeTrials Twin API returned ${response.status}`);
        }
        return (await response.json());
    }
}
