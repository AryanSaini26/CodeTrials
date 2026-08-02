export interface Decision {
    decision: string;
    reason_code: string;
    allowed: boolean;
    enforced: boolean;
}
export interface Session {
    session_id: string;
    status: string;
}
export interface RuntimeOptions {
    baseUrl: string;
    token?: string;
    mode?: "observe" | "warn" | "enforce";
}
export declare class CodeTrialsRuntime {
    private baseUrl;
    private token?;
    private mode;
    constructor(options: RuntimeOptions);
    private headers;
    createSession(agent: string, intent: string): Promise<Session>;
    preflight(sessionId: string, source: Record<string, unknown>): Promise<Decision>;
}
export * from "./intelligence.js";
export * from "./context.js";
export * from "./kernel.js";
export * from "./remediation.js";
export * from "./appsec.js";
export * from "./release.js";
export * from "./incident.js";
export * from "./agentops.js";
export * from "./rollout.js";
export * from "./workgraph.js";
export * from "./skillchain.js";
export * from "./gateway.js";
export * from "./pilot.js";
export * from "./enterprise.js";
export * from "./redteam.js";
export * from "./adr.js";
export * from "./trust.js";
export * from "./sensor.js";
export * from "./console.js";
export * from "./launch.js";
export * from "./market.js";
export * from "./change.js";
export * from "./live.js";
export * from "./mcp-trust.js";
export * from "./exposure.js";
export * from "./control-tower.js";
export * from "./evidence-router.js";
export * from "./assessment.js";
export * from "./contracts.js";
export * from "./exchange.js";
export * from "./signals.js";
export * from "./auditops.js";
export * from "./attestation.js";
export * from "./transactions.js";
export * from "./twin.js";
export * from "./memory-integrity.js";
