// Offline verification for CodeTrials v5.0 Operational Twin golden vectors.
function canonical(value) {
    if (value === null || typeof value !== "object") {
        return JSON.stringify(value);
    }
    if (Array.isArray(value)) {
        return `[${value.map(canonical).join(",")}]`;
    }
    const record = value;
    const keys = Object.keys(record).sort();
    return `{${keys
        .map((key) => `${JSON.stringify(key)}:${canonical(record[key])}`)
        .join(",")}}`;
}
function hex(bytes) {
    return Array.from(new Uint8Array(bytes))
        .map((item) => item.toString(16).padStart(2, "0"))
        .join("");
}
export async function verifyTwinGoldenVector(vector) {
    if (vector.artifact_type !== "codetrials-twin-golden-vector" ||
        vector.payload.artifact_type !== "codetrials-twin-golden-vector") {
        return false;
    }
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(canonical(vector.payload)));
    return hex(digest) === vector.canonical_hash;
}
