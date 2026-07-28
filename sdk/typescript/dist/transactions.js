export const TRANSACTION_API_AREAS = [
    "intents", "plans", "participants", "preconditions", "reservations", "approvals",
    "transactions", "steps", "compensation", "reconciliation", "receipts", "chaos",
    "conformance", "readiness",
];
export class TransactionsClient {
    baseUrl;
    token;
    constructor(baseUrl = "http://127.0.0.1:8765", token) {
        this.baseUrl = baseUrl;
        this.token = token;
    }
    areas() {
        return TRANSACTION_API_AREAS;
    }
    readiness() {
        return this.get("/api/transactions/v1/readiness");
    }
    area(name) {
        return this.get(`/api/transactions/v1/${name}`);
    }
    verify(payload) {
        return this.request("/api/transactions/v1/receipts", {
            method: "POST",
            body: JSON.stringify(payload),
        });
    }
    get(path) {
        return this.request(path, { method: "GET" });
    }
    async request(path, init) {
        const headers = new Headers(init.headers);
        headers.set("Accept", "application/json");
        if (init.body !== undefined)
            headers.set("Content-Type", "application/json");
        if (this.token !== undefined)
            headers.set("Authorization", `Bearer ${this.token}`);
        const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
        if (!response.ok)
            throw new Error(`CodeTrials transaction API returned ${response.status}`);
        return (await response.json());
    }
}
