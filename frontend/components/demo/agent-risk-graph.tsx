"use client";

import {
  Background,
  BackgroundVariant,
  Controls,
  Handle,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useMemo, useState } from "react";
import { HashChip } from "@/components/badges";
import { Badge } from "@/components/ui/badge";
import { evidenceGraph } from "@/lib/data/demo";
import {
  proofTone,
  riskTone,
  TONE_CLASS,
  type ProofStatus,
  type RiskBucket,
  type Tone,
} from "@/lib/design/tokens";
import type { EvidenceGraphNode } from "@/lib/data/types";
import { cn } from "@/lib/utils";

type NodeData = { node: EvidenceGraphNode };

function toneFor(node: EvidenceGraphNode): Tone {
  return node.kind === "proof"
    ? proofTone(node.status as ProofStatus)
    : riskTone(node.status as RiskBucket);
}

function EvidenceNode({ data }: NodeProps<Node<NodeData>>) {
  const node = data.node;
  const tone = toneFor(node);
  return (
    <div
      className={cn(
        "w-[164px] rounded-xl border bg-panel-elevated px-3 py-2.5 shadow-sm",
        TONE_CLASS[tone].border,
      )}
    >
      <Handle type="target" position={Position.Left} className="!border-border !bg-border" />
      <div className="text-[10px] uppercase tracking-wide text-ink-muted">{node.category}</div>
      <div className="mt-0.5 text-sm font-semibold text-ink">{node.label}</div>
      <div className="mt-1.5 flex items-center gap-1.5">
        <Badge tone={tone}>{node.status}</Badge>
      </div>
      {node.hash ? (
        <div className="mt-1.5 font-mono text-[10px] text-ink-muted" title={node.hash}>
          {node.hash.length > 12 ? `${node.hash.slice(0, 10)}…` : node.hash}
        </div>
      ) : null}
      <Handle type="source" position={Position.Right} className="!border-cyan !bg-cyan" />
    </div>
  );
}

const nodeTypes = { evidence: EvidenceNode };

/** The CodeTrials Evidence Graph: Agent → Tool → Permission → Decision → Incident → Trust → Proof. */
export function AgentRiskGraph() {
  const [selected, setSelected] = useState<EvidenceGraphNode>(evidenceGraph[0]);

  const nodes: Node<NodeData>[] = useMemo(
    () =>
      evidenceGraph.map((node, i) => ({
        id: node.id,
        type: "evidence",
        position: { x: (i % 5) * 210, y: Math.floor(i / 5) * 150 },
        data: { node },
      })),
    [],
  );

  const edges: Edge[] = useMemo(
    () =>
      evidenceGraph.slice(1).map((node, i) => ({
        id: `${evidenceGraph[i].id}-${node.id}`,
        source: evidenceGraph[i].id,
        target: node.id,
        animated: true,
        style: { stroke: "#263244" },
      })),
    [],
  );

  const selectedTone = toneFor(selected);

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_280px]">
      <div className="h-[460px] overflow-hidden rounded-2xl border border-border bg-panel">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          proOptions={{ hideAttribution: true }}
          onNodeClick={(_, n) => setSelected((n.data as NodeData).node)}
          nodesDraggable={false}
          nodesConnectable={false}
          edgesFocusable={false}
        >
          <Background variant={BackgroundVariant.Dots} gap={22} color="#1a2432" />
          <Controls showInteractive={false} className="!border-border" />
        </ReactFlow>
      </div>

      <aside className="rounded-2xl border border-border bg-panel-elevated p-4">
        <div className="text-[11px] uppercase tracking-wide text-ink-muted">{selected.category}</div>
        <h3 className="mt-0.5 text-lg font-semibold text-ink">{selected.label}</h3>
        <div className="mt-2">
          <Badge tone={selectedTone} dot>
            {selected.status}
          </Badge>
        </div>
        <p className="mt-3 text-sm text-ink-secondary">{selected.detail}</p>
        {selected.hash ? (
          <div className="mt-3">
            <HashChip value={selected.hash} />
          </div>
        ) : null}
        <p className="mt-4 border-t border-border pt-3 text-xs text-ink-muted">
          Click any node to inspect it. Source-free: categories, buckets, and hashes only.
        </p>
      </aside>
    </div>
  );
}
