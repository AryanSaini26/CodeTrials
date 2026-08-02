export declare const MEMORY_INTEGRITY_API_AREAS: readonly ["objects", "origins", "provenance", "authority", "temporal-validity", "causal-state", "writes", "retrieval", "context-packs", "transactions", "sharing", "monitoring", "repair", "forgetting", "influence", "backends", "benchmarks", "readiness"];
export type MemoryIntegrityArea = (typeof MEMORY_INTEGRITY_API_AREAS)[number];
export interface MemoryGoldenVector {
    artifact_type: "codetrials-memory-golden-vector";
    schema_version: "5.1";
    vector_id: string;
    context_pack_hash: string;
    memory_policy_hash: string;
    included_memory_hashes: string[];
    decision: string;
    canonical_hash: string;
}
/** HTTP client matching the source-free Python v5.1 Memory Integrity API. */
export declare class MemoryIntegrityClient {
    private readonly baseUrl;
    private readonly token?;
    constructor(baseUrl?: string, token?: string | undefined);
    areas(): readonly MemoryIntegrityArea[];
    readiness(): Promise<Record<string, unknown>>;
    area(name: MemoryIntegrityArea): Promise<Record<string, unknown>>;
    verify(name: MemoryIntegrityArea, payload: Record<string, unknown>): Promise<Record<string, unknown>>;
    pilotAppliance(): Promise<Record<string, unknown>>;
    commercialOffer(): Promise<Record<string, unknown>>;
    private get;
    private request;
}
