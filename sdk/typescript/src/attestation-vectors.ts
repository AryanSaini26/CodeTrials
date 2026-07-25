// Offline structural verification for CodeTrials v4.8 cross-language golden vectors.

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

function canonical(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map(canonical).join(",")}]`;
  }
  const record = value as Record<string, unknown>;
  const keys = Object.keys(record).sort();
  return `{${keys
    .map((key) => `${JSON.stringify(key)}:${canonical(record[key])}`)
    .join(",")}}`;
}

function hex(bytes: ArrayBuffer): string {
  return Array.from(new Uint8Array(bytes))
    .map((item) => item.toString(16).padStart(2, "0"))
    .join("");
}

export async function verifyAttestationGoldenVector(
  vector: AttestationGoldenVector,
): Promise<boolean> {
  if (
    vector.artifact_type !== "codetrials-attestation-golden-vector" ||
    vector.schema_version !== "4.8" ||
    vector.expected.valid !== true ||
    vector.expected.verdict !== "runtime_binding_verified"
  ) {
    return false;
  }
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(canonical(vector.payload)),
  );
  return hex(digest) === vector.payload_hash;
}
