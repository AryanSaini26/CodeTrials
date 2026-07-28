export function hasTransactionGoldenShape(value) {
    if (typeof value !== "object" || value === null)
        return false;
    const candidate = value;
    return typeof candidate.canonical_hash === "string" && typeof candidate.payload === "object";
}
