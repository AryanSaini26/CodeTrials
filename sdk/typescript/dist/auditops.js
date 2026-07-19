// CodeTrials AuditOps SDK (TypeScript).
//
// Source-free local/self-hosted client for v4.6 technical testing workflows.
// No certification, accreditation, audit opinion, legal conclusion, or insurance decision is made.
export class AuditOpsClient {
    baseUrl;
    token;
    constructor(options) {
        this.baseUrl = options.baseUrl.replace(/\/$/, "");
        this.token = options.token;
    }
    headers() {
        const headers = { "Content-Type": "application/json" };
        if (this.token) {
            headers["Authorization"] = `Bearer ${this.token}`;
        }
        return headers;
    }
    async get(path) {
        const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
        if (!response.ok) {
            throw new Error(`auditops API error ${response.status}`);
        }
        return (await response.json());
    }
    summary() {
        return this.get("/api/auditops/v1");
    }
    area(name) {
        return this.get(`/api/auditops/v1/${encodeURIComponent(name)}`);
    }
    async commercialOffers() {
        const summary = await this.summary();
        return summary.commercial_offers ?? [];
    }
    async frontendRoutes() {
        const summary = await this.summary();
        return summary.frontend_routes ?? [];
    }
}
