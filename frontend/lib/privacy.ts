// Source-free UI guard. Mirrors docs/design/source-free-ui-rules.md.
// The frontend renders only categories, buckets, hashes, reason codes, and signatures.

/** Keys that must never appear in a rendered view model. */
export const FORBIDDEN_KEYS = [
  "source_code",
  "code",
  "diff",
  "patch",
  "prompt",
  "completion",
  "raw_log",
  "log",
  "terminal_output",
  "stdout",
  "stderr",
  "tool_response",
  "response",
  "secret",
  "token",
  "password",
  "api_key",
  "file_path",
  "path",
  "repo_name",
  "repository",
  "email",
  "username",
  "url",
];

/** Substrings that must never appear in rendered product text. */
export const FORBIDDEN_SUBSTRINGS = [
  "-----BEGIN",
  "secret_value",
  "password:",
  "api_key",
  "sk-live",
  "ghp_",
  "aws_secret",
];

/** Fake-claim phrases the product must never make. */
export const FAKE_CLAIM_PHRASES = [
  "trusted by",
  "fortune 500",
  "our customers",
  "customers trust",
  "increased revenue",
  "millions in revenue",
  "soc 2 certified",
  "iso certified",
  "guaranteed compliance",
  "5-star",
  "testimonial",
  "in production at",
];

function walkKeys(value: unknown, hits: string[]): void {
  if (Array.isArray(value)) {
    value.forEach((item) => walkKeys(item, hits));
  } else if (value && typeof value === "object") {
    for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
      if (FORBIDDEN_KEYS.includes(key.toLowerCase())) {
        hits.push(key);
      }
      walkKeys(child, hits);
    }
  }
}

/** Return the forbidden keys found in a view model (empty means source-free). */
export function findForbiddenKeys(value: unknown): string[] {
  const hits: string[] = [];
  walkKeys(value, hits);
  return hits;
}

/** Throw if a view model carries any forbidden key. Use in dev/tests. */
export function assertSourceFree(value: unknown, context = "view model"): void {
  const hits = findForbiddenKeys(value);
  if (hits.length > 0) {
    throw new Error(`Source-free violation in ${context}: ${hits.join(", ")}`);
  }
}
