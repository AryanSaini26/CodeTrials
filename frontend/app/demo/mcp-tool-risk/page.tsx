import Link from "next/link";
import { AgentRiskGraph } from "@/components/demo/agent-risk-graph";
import { HashChip } from "@/components/badges";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Card, CardBody, CardTitle } from "@/components/ui/card";

export const metadata = {
  title: "MCP / tool access risk — CodeTrials demo",
  description:
    "How a network-capable MCP tool call becomes a source-free incident, trust gap, and proof.",
};

const CHECKS = [
  { k: "mcp_auth_missing", d: "The MCP server presented no auth metadata." },
  { k: "mcp_scope_too_broad", d: "The requested scope exceeded the task." },
  { k: "mcp_server_unattested", d: "The server was not attested." },
  { k: "network_access", d: "The tool requested network egress." },
];

export default function McpToolRiskPage() {
  return (
    <>
      <SiteHeader active="/demo" />
      <main className="mx-auto max-w-content px-5 py-10">
        <Link href="/demo" className="text-sm text-ink-secondary hover:text-ink">
          ← Interactive threat demo
        </Link>
        <p className="mt-4 text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">
          MCP / tool access risk · local_demo
        </p>
        <h1 className="mt-2 max-w-3xl text-balance text-4xl font-bold">
          When an MCP tool asks for the network.
        </h1>
        <p className="mt-3 max-w-2xl text-ink-secondary">
          Network access plus unknown-sensitive data is the classic exfiltration chain. CodeTrials
          records the posture as categories and hashes — never the tool request or response.
        </p>

        <div className="mt-6">
          <SourceFreeBanner />
        </div>

        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {CHECKS.map((c) => (
            <Card key={c.k}>
              <CardTitle>
                <span className="font-mono text-[13px] text-warn">{c.k}</span>
              </CardTitle>
              <CardBody className="mt-1.5">{c.d}</CardBody>
            </Card>
          ))}
        </div>

        <section className="mt-12">
          <h2 className="mb-2 text-2xl">Evidence Graph — the tool risk chain</h2>
          <p className="mb-5 flex flex-wrap items-center gap-2 text-ink-secondary">
            The network tool call links to a signed proof
            <HashChip value="ctsensorpf_7ca4ab67ebb0" label="proof" />
          </p>
          <AgentRiskGraph />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
