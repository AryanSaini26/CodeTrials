export interface AttestationGoldenVector {
    artifact_type: "codetrials-attestation-golden-vector";
    schema_version: "4.8";
    vector_id: string;
    payload: Record<string, unknown>;
    payload_hash: string;
    expected: {
        valid: boolean;
        verdict: string;
    };
}
export declare function verifyAttestationGoldenVector(vector: AttestationGoldenVector): Promise<boolean>;
