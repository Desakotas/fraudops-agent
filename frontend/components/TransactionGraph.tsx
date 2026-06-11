"use client";

import { Transaction } from "@/lib/types";

type NodePosition = { id: string; x: number; y: number; role: string };

export function TransactionGraph({
  accountId,
  transactions,
}: {
  accountId: string;
  transactions: Transaction[];
}) {
  const incoming = Array.from(
    new Set(
      transactions
        .filter((tx) => tx.to_account_id === accountId)
        .map((tx) => tx.from_account_id),
    ),
  );
  const outgoing = Array.from(
    new Set(
      transactions
        .filter((tx) => tx.from_account_id === accountId)
        .map((tx) => tx.to_account_id),
    ),
  );
  const nodes: NodePosition[] = [
    ...incoming.map((id, index) => ({
      id,
      x: 90,
      y: 60 + index * (210 / Math.max(incoming.length, 1)),
      role: "incoming",
    })),
    { id: accountId, x: 310, y: 165, role: "focus" },
    ...outgoing.map((id, index) => ({
      id,
      x: 530,
      y: 42 + index * (245 / Math.max(outgoing.length, 1)),
      role: "outgoing",
    })),
  ];
  const position = new Map(nodes.map((node) => [node.id, node]));

  return (
    <div className="graph-wrap">
      <svg viewBox="0 0 620 330" role="img" aria-label="Transaction network">
        <defs>
          <marker
            id="arrow"
            markerWidth="8"
            markerHeight="8"
            refX="7"
            refY="3"
            orient="auto"
          >
            <path d="M0,0 L0,6 L8,3 z" fill="#667085" />
          </marker>
        </defs>
        {transactions.map((tx) => {
          const from = position.get(tx.from_account_id);
          const to = position.get(tx.to_account_id);
          if (!from || !to) return null;
          return (
            <g key={tx.transaction_id}>
              <line
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
                className="graph-edge"
                markerEnd="url(#arrow)"
              />
              <text
                x={(from.x + to.x) / 2}
                y={(from.y + to.y) / 2 - 6}
                className="edge-label"
              >
                ${(tx.amount / 1000).toFixed(1)}k
              </text>
            </g>
          );
        })}
        {nodes.map((node) => (
          <g key={node.id}>
            <circle
              cx={node.x}
              cy={node.y}
              r={node.role === "focus" ? 29 : 20}
              className={`graph-node ${node.role}`}
            />
            <text
              x={node.x}
              y={node.y + 4}
              textAnchor="middle"
              className="node-label"
            >
              {node.id.replace("ACCT-", "")}
            </text>
          </g>
        ))}
      </svg>
      <div className="graph-legend">
        <span><i className="legend-focus" /> Reviewed account</span>
        <span><i className="legend-related" /> Related account</span>
      </div>
    </div>
  );
}

