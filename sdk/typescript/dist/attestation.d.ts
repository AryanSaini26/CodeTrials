import { type AttestationGoldenVector } from "./attestation-vectors.js";
export declare const ATTESTATION_API_AREAS: readonly ["manifests", "provenance", "references", "endorsements", "evidence", "verification", "results", "workload-identity", "secret-release", "receipts", "monitoring", "provider-status", "readiness"];
export type AttestationArea = (typeof ATTESTATION_API_AREAS)[number];
export interface AttestationVerifierResult {
    ok: boolean;
    artifact_type: string;
    summary: string;
    details: string[];
}
export declare class AttestationClient {
    private readonly baseUrl;
    private readonly token?;
    constructor(baseUrl?: string, token?: string | undefined);
    areas(): readonly AttestationArea[];
    readiness(): Promise<Record<string, unknown>>;
    providerStatus(): Promise<Record<string, unknown>>;
    area(name: AttestationArea): Promise<Record<string, unknown>>;
    verify(payload: Record<string, unknown>): Promise<AttestationVerifierResult>;
    verifyGoldenFixture(vector: AttestationGoldenVector): Promise<boolean>;
    private get;
    private request;
}
export type { AttestationGoldenVector };
