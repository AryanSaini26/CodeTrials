export interface TwinGoldenVector {
    artifact_type: "codetrials-twin-golden-vector";
    vector_id: string;
    payload: Record<string, unknown>;
    canonical_hash: string;
}
export declare function verifyTwinGoldenVector(vector: TwinGoldenVector): Promise<boolean>;
