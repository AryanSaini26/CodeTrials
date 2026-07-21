import { describe, expect, it } from "vitest";
import {
  UNDERWRITING_AREAS,
  UnderwritingClient,
  detectUnderwritingArtifactType,
  verifyUnderwritingArtifactPayload,
} from "@/lib/underwriting-client";

function jsonResponse(payload: Record<string, unknown>, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("underwriting TypeScript client", () => {
  it("calls the source-free local API with shared v4.7 area semantics", async () => {
    const requests: Array<{ input: string; authorization: string | null }> = [];
    const fetchImpl: typeof fetch = async (input, init) => {
      const headers = new Headers(init?.headers);
      requests.push({
        input: String(input),
        authorization: headers.get("Authorization"),
      });
      return jsonResponse({
        api_version: "4.7",
        areas: [...UNDERWRITING_AREAS],
        privacy: "source-free local underwriting API",
      });
    };
    const client = new UnderwritingClient({
      baseUrl: "http://127.0.0.1:8765/",
      token: "local-token",
      fetchImpl,
    });

    const payload = await client.index();

    expect(payload["api_version"]).toBe("4.7");
    expect(requests).toEqual([
      {
        input: "http://127.0.0.1:8765/api/underwriting/v1",
        authorization: "Bearer local-token",
      },
    ]);
  });

  it("exposes typed helpers for conformance, routes, offers, readiness, and areas", async () => {
    const paths: string[] = [];
    const fetchImpl: typeof fetch = async (input) => {
      paths.push(String(input));
      return jsonResponse({ status: "available", privacy: "source-free projection" });
    };
    const client = new UnderwritingClient({ fetchImpl });

    await client.readiness();
    await client.conformance("privacy");
    await client.commercialOffers();
    await client.frontendRoutes();
    await client.area("claims-evidence");

    expect(paths).toEqual([
      "/api/underwriting/v1/readiness",
      "/api/underwriting/v1/conformance?target=privacy",
      "/api/underwriting/v1/commercial-offers",
      "/api/underwriting/v1/frontend-routes",
      "/api/underwriting/v1/claims-evidence",
    ]);
  });

  it("rejects failed API calls and source-bearing responses", async () => {
    const failed = new UnderwritingClient({
      fetchImpl: async () => jsonResponse({ detail: "nope" }, 401),
    });
    await expect(failed.index()).rejects.toThrow(/401/);

    const privateResponse = new UnderwritingClient({
      fetchImpl: async () => jsonResponse({ email: "private@example.invalid" }),
    });
    await expect(privateResponse.index()).rejects.toThrow(/Source-free violation/);
  });

  it("verifies public signed underwriting artifact payloads without a server", () => {
    const contribution = {
      schema_version: "4.7",
      contribution_id: "contribution-demo",
      payload_hash: "sha256:abc",
    };

    const direct = verifyUnderwritingArtifactPayload(contribution);
    const viaClient = new UnderwritingClient().verifyArtifactPayload(contribution);

    expect(detectUnderwritingArtifactType(contribution)).toBe(
      "codetrials-underwriting-data-contribution",
    );
    expect(direct).toEqual(viaClient);
    expect(viaClient.ok).toBe(true);
    expect(viaClient.reasonCodes).toContain("UNDERWRITING_TECHNICAL_FACTS_ONLY");
  });

  it("fails private or unknown artifact payloads safely", () => {
    const privateResult = verifyUnderwritingArtifactPayload({
      schema_version: "4.7",
      token: "secret",
    });
    const unknownResult = verifyUnderwritingArtifactPayload({ schema_version: "4.7" });

    expect(privateResult.ok).toBe(false);
    expect(privateResult.artifactType).toBe("codetrials-underwriting-private-or-regulated");
    expect(unknownResult.ok).toBe(false);
    expect(unknownResult.artifactType).toBe("codetrials-underwriting-unknown");
  });
});
