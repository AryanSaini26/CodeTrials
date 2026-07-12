import { describe, expect, it } from "vitest";
import {
  assertSourceFree,
  FAKE_CLAIM_PHRASES,
  findForbiddenKeys,
} from "@/lib/privacy";
import { proofTone, riskTone } from "@/lib/design/tokens";

describe("source-free privacy guard", () => {
  it("accepts a source-free view model", () => {
    const vm = {
      agent_category: "claude_code",
      risk_bucket: "high",
      proof_status: "valid",
      artifact_hash: "abc123",
    };
    expect(findForbiddenKeys(vm)).toEqual([]);
    expect(() => assertSourceFree(vm)).not.toThrow();
  });

  it("flags forbidden keys", () => {
    expect(findForbiddenKeys({ prompt: "x" })).toContain("prompt");
    expect(findForbiddenKeys({ nested: [{ repo_name: "y" }] })).toContain("repo_name");
    expect(() => assertSourceFree({ secret: "z" })).toThrow(/source-free/i);
  });

  it("declares fake-claim phrases", () => {
    expect(FAKE_CLAIM_PHRASES).toContain("fortune 500");
    expect(FAKE_CLAIM_PHRASES).toContain("trusted by");
  });
});

describe("design tokens", () => {
  it("maps risk to tone", () => {
    expect(riskTone("critical")).toBe("crit");
    expect(riskTone("low")).toBe("good");
  });

  it("maps proof status to tone", () => {
    expect(proofTone("valid")).toBe("cyan");
    expect(proofTone("invalid")).toBe("crit");
  });
});
